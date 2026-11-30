"""Offline audit of the cached release prefix and an independent Fourier grid check."""

import argparse
import hashlib
import io
import json
from pathlib import Path

from screen import (HERE,OUT,Wave,event_def,rounded_filter,prediction_metrics,
                    np,special,stats,threadpool_limits)
from scipy.integrate import solve_ivp


def recover_prefix(path):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest() != '9310a671fbf5e6260fbf958ab8fbdafffeb24613d7087a5131c4cd01254bc8d9':
        raise ValueError('Unexpected source prefix')
    start = data.index(b'\x93NUMPY',data.index(b'vecs.npy'))
    buf=io.BytesIO(data); buf.seek(start)
    ver=np.lib.format.read_magic(buf)
    if ver != (1,0):
        raise ValueError('Unexpected NPY version')
    shape, fortran, dtype=np.lib.format.read_array_header_1_0(buf)
    if shape != (10000,41,392) or fortran or dtype != np.dtype('<f4'):
        raise ValueError('Unexpected archive layout')
    per_row=shape[1]*shape[2]
    n=(len(data)-buf.tell())//(per_row*dtype.itemsize)
    return np.frombuffer(data,offset=buf.tell(),dtype=dtype,count=n*per_row).reshape(n,*shape[1:])


def dynamics_check(sim):
    # Independent pseudospectral RHS: multiply fields in space, then explicitly
    # project in Fourier space after taking divergence. 64² de-aliases this medium.
    n=sim.grid; k=sim.k; i,j=k.T; m=len(i)
    kk=2*np.pi*np.fft.fftfreq(n,d=1/n)
    c=1+.5*np.sin(2*np.pi*sim.xx)*np.sin(2*np.pi*sim.yy)
    rng=np.random.default_rng(14)
    u0,v0=(rng.normal(size=(2,2*m))*.02)
    def rhs(_t,z):
        u,v=np.split(z,2)
        uh=np.zeros((n,n),complex)
        uh[i,j]=u[:m]+1j*u[m:]; uh[-i,-j]=uh[i,j].conj()
        dx=np.fft.fft2(c*np.fft.ifft2(1j*kk[:,None]*uh).real)
        dy=np.fft.fft2(c*np.fft.ifft2(1j*kk[None,:]*uh).real)
        lap=(1j*kk[:,None]*dx+1j*kk[None,:]*dy)[i,j]
        return np.r_[v, np.r_[lap.real,lap.imag]-.2*v]
    times=np.array([sim.cut*sim.dt,sim.future[-1]*sim.dt])
    ode=solve_ivp(rhs,(0,times[-1]),np.r_[u0,v0],method='DOP853',rtol=2e-9,atol=1e-11,t_eval=times)
    if not ode.success: raise RuntimeError(ode.message)
    errors=[]
    for pos,t in enumerate(times):
        ou,ov=sim.state_maps(t)
        exact=ou@u0+ov@v0
        grid=ode.y[np.r_[sim.low,m+sim.low],pos]
        errors.append(float(np.linalg.norm(exact-grid)/np.linalg.norm(grid)))
    return dict(method='Independent FFT pseudospectral RHS plus DOP853 vs modal propagation, same finite Galerkin grid',
                times=times.tolist(),relative_low_field_errors=errors,ode_evaluations=ode.nfev)


def binary_oracles(indicators):
    alive=(~indicators)
    independent=1-alive.mean(axis=0).prod()
    nohit=alive[:,0].mean()
    for i in range(1,alive.shape[1]):
        n=alive[:,i-1].sum()
        nohit *= ((alive[:,i-1]&alive[:,i]).sum()/n) if n else 0.
    return dict(empirical=float(indicators.any(axis=1).mean()),independent=float(independent),markov_adjacent=float(1-nohit))


def original_check(release,sim,config,normals):
    y=release.astype(np.float64); u=y[:,:,:196]; v=y[:,:,196:]; du=np.diff(u,axis=1)/sim.dt
    mean=sim.h_low @ u[0,0]
    all_ones=sim.displacement_factor(np.ones((sim.grid,sim.grid)))
    design=np.column_stack((sim.h_u@all_ones,sim.h_v*sim.kick_scale))
    s_trace=u[:,sim.future,:]@sim.sensor_row
    cutoff=len(u)//2
    th=np.quantile(np.column_stack((s_trace[:cutoff].max(axis=1),s_trace[:cutoff,-1])),config['quantile'],axis=0)
    truth=event_def(s_trace[cutoff:],th)
    scores={}
    for r in config['histories_displacements']:
        estimator,obs_mean=rounded_filter(design,mean,r,sim,config,normals)
        if r==1:
            ob=u[:,sim.cut,:]
        else:
            first=sim.cut-r+2
            ob=y[:,first:sim.cut+1,:].reshape(len(y),-1)
        p=estimator.probability(ob[cutoff:]-obs_mean,mean[sim.past_size:],th)
        scores[f'rounded_all_ones_prior_r{r}']=prediction_metrics(p,truth)
        expected=(ob[cutoff:]-obs_mean)@estimator.gain.T+mean[sim.past_size:]
        scores[f'rounded_all_ones_prior_r{r}']['max_abs_predicted_sensor_mean']=float(np.max(abs(expected)))
    # At t=0.025 the smallest modes receive very little hidden-mode scattering.
    # Disagreement here can be examined without fitting a parameter to test labels.
    init=np.zeros(2*sim.modes)
    init[np.r_[sim.low,sim.modes+sim.low]]=u[0,0]
    first,_=sim.state_maps(sim.dt)
    inner=np.tile(sim.k2[sim.low] <= 9,2)
    inner_mean=u[:cutoff,1,:].mean(axis=0)
    err=float(np.linalg.norm((first@init-inner_mean)[inner])/np.linalg.norm(inner_mean[inner]))
    return dict(group=31,source='coarse-grained-forecasting-benchmark/het-waves',
                revision='41d0bd5b1564ffea1296907cdf711aa31e0d6d23',
                source_member='truth_bank/group_0031.npz:vecs.npy',source_prefix_bytes=1048576,
                source_prefix_sha256='9310a671fbf5e6260fbf958ab8fbdafffeb24613d7087a5131c4cd01254bc8d9',
                complete_rows=len(y),stored_float32_rows_sha256=hashlib.sha256(release.tobytes()).hexdigest(),
                stable_initial_displacement_max_range=float(np.ptp(u[:,0,:],axis=0).max()),
                initial_proxy_absmax=float(np.abs(v[:,0,:]).max()),backward_max=float(abs(du-v[:,1:]).max()),
                forward_max=float(abs(du-v[:,:-1]).max()),backward_relative_l2=float(np.linalg.norm(du-v[:,1:])/np.linalg.norm(du)),
                threshold_rows=list(range(cutoff)),test_rows=list(range(cutoff,len(y))),thresholds=th.tolist(),
                early_low_mode_relative_error_zero_hidden_mean_vs_calibration=err,
                max_abs_test_sensor=float(abs(s_trace[cutoff:]).max()),
                binary_in_sample_oracles_for_our_sensor_only=binary_oracles(s_trace[cutoff:]>th[0]),
                base_rate=prediction_metrics(np.full(truth.shape,.3),truth),out_of_model_scores=scores)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cached-prefix',type=Path)
    args=parser.parse_args()
    rows=OUT/'official_group0031_first16.npz'
    if args.cached_prefix:
        np.savez_compressed(rows, vecs=recover_prefix(args.cached_prefix))
    with np.load(rows) as local: release=local['vecs']
    cfg=json.loads((HERE/'protocol.json').read_text())
    with threadpool_limits(limits=1):
        sim=Wave(cfg)
        normals=special.ndtri(stats.qmc.Sobol(len(cfg['future_indices']),scramble=True,seed=8414).random_base2(8))
        checks=dict(independent_solver=dynamics_check(sim),official_subset=original_check(release,sim,cfg,normals))
    (OUT/'source_audit.json').write_text(json.dumps(checks,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
