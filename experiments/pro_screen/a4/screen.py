"""Run the predeclared independent wave and matched-pair tests on CPU."""

import os
for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[name] = '1'

import argparse
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import scipy
from scipy import linalg, special, stats
from threadpoolctl import threadpool_limits

from wave_physics import Wave


HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2]/'results'/'pro_screen'/'a4'


def rng_for(g, stream, seed):
    return np.random.default_rng(np.random.SeedSequence([seed,g,stream]))


def row_svd(matrix, rcond):
    scale = np.linalg.norm(matrix,axis=1)
    scale = np.maximum(scale,1e-15)
    left, s, right = linalg.svd(matrix/scale[:,None],full_matrices=False,check_finite=False)
    keep = s > s[0]*rcond
    return scale, left[:,keep], s[keep], right[keep]


class ConditionalPath:
    def __init__(self, observed, future, rcond, normals, noise_sd=None):
        if noise_sd is None:
            scale, left, s, right = row_svd(observed,rcond)
        else:
            scale = np.maximum(noise_sd,1e-18)
            left, s, right = linalg.svd(observed/scale[:,None],full_matrices=False,check_finite=False)
        self.rank = len(s)
        cross = future @ right.T
        weights = 1/s if noise_sd is None else s/(1+s*s)
        self.gain = ((cross*weights) @ left.T)/scale
        leftover = future - cross @ right
        cov = leftover @ leftover.T
        if noise_sd is not None:
            conditional = cross/np.sqrt(1+s*s)
            cov += conditional @ conditional.T
        self.end_sd = np.sqrt(cov[-1,-1])
        eig, vec = linalg.eigh(cov,check_finite=False)
        self.noise = (normals*np.sqrt(np.maximum(eig,0))) @ vec.T
        self.rel_residual = float(np.sqrt(np.trace(cov))/np.linalg.norm(future))

    def probability(self, observations, mean, thresholds):
        expected = observations @ self.gain.T + mean
        if not np.isfinite(expected).all() or not np.isfinite(self.noise).all():
            raise FloatingPointError('Nonfinite value in the predicted observation law')
        sims = expected[:,None,:] + self.noise[None,:,:]
        path = (sims.max(axis=-1) > thresholds[0]).mean(axis=1)
        # The final-time marginal is univariate Gaussian and needs no integration.
        # Its variance is recovered from the exact residual loading, not QMC.
        end = special.ndtr((expected[:,-1]-thresholds[1])/max(self.end_sd,1e-16))
        return np.vstack((path,end)).T


def event_def(values, thresholds):
    return np.column_stack((values.max(axis=1)>thresholds[0],values[:,-1]>thresholds[1])).astype(float)


def prediction_metrics(p, truth):
    result = {}
    for j,key in enumerate(('event','endpoint')):
        v, y = p[:,j], truth[:,j]
        bins = np.minimum((5*v).astype(int),4)
        counts = np.bincount(bins,minlength=5)
        residual = np.bincount(bins,weights=v-y,minlength=5)
        result[key] = dict(brier=float(np.mean((v-y)**2)), bias=float(np.mean(v-y)),
                           incidence=float(y.mean()), mean_prediction=float(v.mean()),
                           ece5=float(abs(residual).sum()/len(y)),
                           bin_counts=counts.tolist(),bin_residual_sums=residual.tolist())
    return result


def fit_filter(design, r, sim, config, normals):
    obs, future = sim.slices(r)
    return ConditionalPath(design[obs],design[future],config['filter_rcond'],normals)


def native_rows(values, r, sim):
    if r == 1:
        return values
    f = values.reshape(r,sim.n_obs,-1)
    return np.concatenate((f[1:],np.diff(f,axis=0)/sim.dt),axis=1).reshape((r-1)*2*sim.n_obs,-1)


def rounded_filter(design,mean,r,sim,config,normals):
    obs,fut = sim.slices(r)
    # Use every published register including redundant displacement observations.
    obs_design = native_rows(design[obs],r,sim)
    obs_mean = native_rows(mean[obs,None],r,sim).ravel()
    noise = np.finfo(np.float32).eps/np.sqrt(12) * np.hypot(np.linalg.norm(obs_design,axis=1),obs_mean)
    model = ConditionalPath(obs_design,design[fut],config['filter_rcond'],normals,noise_sd=noise)
    return model,obs_mean


def draw(n, du, sim, mean, rng):
    kicks = sim.kicks(rng,n) @ sim.h_v.T
    vals = rng.normal(size=(n,du.shape[1])) @ du.T + kicks + mean
    return vals, kicks


def pair_experiment(g, du, sim, mean, thresholds, models, config):
    reports = {}
    for r in config['match_histories_displacements']:
        obs, fut = sim.slices(r)
        records = []
        for center_set in range(config['match_center_sets_per_group']):
            rng = rng_for(g,1000+r*10+center_set,config['seed'])
            centers = rng.uniform(size=(3,2))
            design = np.column_stack((du,sim.h_v @ sim.kick_factor(centers)))
            _, _, s, right = row_svd(design[obs],config['matching_rcond'])
            n = config['pairs_per_center_set']
            a = rng.normal(size=(n,design.shape[1]))
            b = rng.normal(size=a.shape)
            delta = b-a
            # Shared row-space projection and independent normal null-space draws.
            b = a + delta - (delta @ right.T) @ right
            ya, yb = a @ design.T + mean, b @ design.T + mean
            dx = (ya[:,obs] - yb[:,obs]).reshape(n,r,sim.n_obs)
            true_a, true_b = event_def(ya[:,fut],thresholds), event_def(yb[:,fut],thresholds)
            pair = dict(pairs=n,rank=len(s),latent=design.shape[1],
                        worst_u=float(abs(dx).max()),worst_vhat=float(abs(np.diff(dx,axis=1)).max()/sim.dt),
                        discordance=(true_a != true_b).mean(axis=0).tolist(),
                        past_rms=float(np.sqrt(np.mean((ya[:,:obs.start]-yb[:,:obs.start])**2))),
                        future_sensor_rms=float(np.sqrt(np.mean((ya[:,fut]-yb[:,fut])**2))))
            for h in (3,5,9):
                inputs, _ = sim.slices(h)
                pa = models[h].probability(ya[:,inputs]-mean[inputs],mean[fut],thresholds)
                pb = models[h].probability(yb[:,inputs]-mean[inputs],mean[fut],thresholds)
                dp, dy = pa-pb, true_a-true_b
                # Mean per trajectory Brier advantage versus the two probabilities pooled.
                gain = (dp*dy/2 - dp**2/4).mean(axis=0)
                pair[f'within_pair_brier_gain_r{h}'] = gain.tolist()
                pair[f'risk_spread_r{h}'] = np.mean(abs(dp),axis=0).tolist()
            records.append(pair)
        reports[f'r{r}']=records
    return reports


def one_group(g, config, sim, normals):
    u0, mask = sim.group(rng_for(g,1,config['seed']))
    mean = sim.h_low @ u0
    du = sim.h_u @ sim.displacement_factor(mask)
    design = np.column_stack((du,sim.h_v*sim.kick_scale))
    calibration, _ = draw(config['threshold_only_draws'],du,sim,mean,rng_for(g,2,config['seed']))
    _, f = sim.slices(1)
    thresholds = np.quantile(np.column_stack((calibration[:,f].max(axis=1),calibration[:,-1])),
                             config['quantile'],axis=0)
    values, kicks = draw(config['evaluation_draws_per_group'],du,sim,mean,rng_for(g,3,config['seed']))
    truth = event_def(values[:,f],thresholds)
    models, results = {}, {}
    prior = np.broadcast_to(1-config['quantile'],truth.shape)
    results['base_rate'] = prediction_metrics(prior,truth)
    for r in config['histories_displacements']:
        obs, future = sim.slices(r)
        model = fit_filter(design,r,sim,config,normals)
        models[r] = model
        p = model.probability(values[:,obs]-mean[obs],mean[future],thresholds)
        scores = prediction_metrics(p,truth)
        scores.update(rank=model.rank,relative_unexplained_sensor_sd=model.rel_residual)
        results[f'gaussian_r{r}'] = scores
        rounded, obs_mean = rounded_filter(design,mean,r,sim,config,normals)
        observed = native_rows(values[:,obs].T,r,sim).T.astype(np.float32).astype(float)
        p_rounded = rounded.probability(observed-obs_mean,mean[future],thresholds)
        results[f'rounded_gaussian_r{r}'] = prediction_metrics(p_rounded,truth)
        results[f'rounded_gaussian_r{r}']['relative_unexplained_sensor_sd'] = rounded.rel_residual
        if r in (3,9):
            genie = fit_filter(du,r,sim,config,normals)
            p_star = genie.probability(values[:,obs]-mean[obs]-kicks[:,obs],mean[future]+kicks[:,future],thresholds)
            scores = prediction_metrics(p_star,truth)
            scores.update(rank=genie.rank,relative_unexplained_sensor_sd=genie.rel_residual,
                          squared_gap_to_gaussian=np.mean((p_star-p)**2,axis=0).tolist())
            results[f'known_kicks_r{r}'] = scores
    return dict(group=g,mask_fraction=mask.mean(),thresholds=thresholds.tolist(),scores=results,
                matches=pair_experiment(g,du,sim,mean,thresholds,models,config))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--groups',nargs='*',type=int,default=list(range(32)))
    parser.add_argument('--output',type=Path,default=OUT)
    args=parser.parse_args()
    config_path = HERE/'protocol.json'
    config = json.loads(config_path.read_text())
    digest = hashlib.sha256(config_path.read_bytes()).hexdigest()
    args.output.mkdir(exist_ok=True,parents=True)
    normals = special.ndtri(stats.qmc.Sobol(len(config['future_indices']),scramble=True,seed=8414).random_base2(
        int(np.log2(config['conditional_probability_quadrature_draws']))))
    with threadpool_limits(limits=1):
        sim = Wave(config)
        for group in args.groups:
            start=time.monotonic()
            rec=one_group(group,config,sim,normals)
            rec.update(protocol_sha256=digest,seconds=time.monotonic()-start,
                       precision_check_sha256=hashlib.sha256((HERE/'precision_check.json').read_bytes()).hexdigest(),
                       numpy=np.__version__,scipy=scipy.__version__)
            # macOS Accelerate can leave floating status flags set after GEMM. Python
            # checks every recorded scalar here independently of those status flags.
            serialized=json.dumps(rec,indent=2,allow_nan=False)+'\n'
            (args.output/f'group_{group:02d}.json').write_text(serialized)
            print(f'group {group:02d} {rec["seconds"]:.1f}s',flush=True)


if __name__ == '__main__':
    main()
