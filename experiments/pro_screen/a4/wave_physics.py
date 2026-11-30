"""Independent Fourier-Galerkin solver for the fixed heterogeneous wave equation."""

import numpy as np
from scipy import linalg, ndimage


def half_modes(radius):
    # Same order as the authors' fftfreq Hermitian-half mapping.
    order = list(range(radius + 1)) + list(range(-radius, 0))
    return np.array([(x, y) for x in order for y in order
                     if (x > 0 or (x == 0 and y > 0)) and x*x + y*y <= radius*radius])


def medium_coeff(v):
    x, y = v[..., 0], v[..., 1]
    return ((x == 0) & (y == 0)).astype(float) - 0.125 * x * y * ((abs(x) == 1) & (abs(y) == 1))


class Wave:
    def __init__(self, config):
        self.k = half_modes(18)
        k2 = (self.k**2).sum(axis=1)
        self.low = np.flatnonzero(k2 <= 8**2)
        self.hu = np.flatnonzero((k2 > 8**2) & (k2 <= 16**2))
        self.hv = np.flatnonzero(k2 > 8**2)
        self.modes = len(self.k)
        self.k2 = k2
        self.dt = config['dt']
        self.cut = config['cut_index']
        self.times = list(range(self.cut - max(config['histories_displacements']) + 1, self.cut + 1))
        self.future = config['future_indices']
        self.sensor = np.asarray(config['sensor_xy'])
        self.grid = 64
        pos = np.arange(self.grid) / self.grid
        self.xx, self.yy = np.meshgrid(pos, pos, indexing='ij')
        self.kicks_k = self.k[self.hv]
        self.kick_kernel = 2*np.pi*.03**2 * np.exp(-2*np.pi**2*.03**2 * self.k2[self.hv])
        # E[v_k v_k*] follows exactly by integration over uniform kick centers.
        self.kick_scale = np.tile(np.sqrt(3/2) * 165 * self.kick_kernel, 2)
        self.n_obs = 2*len(self.low)
        self.past_size = len(self.times)*self.n_obs

        diff = self.k[:, None, :] - self.k[None, :, :]
        plus = self.k[:, None, :] + self.k[None, :, :]
        dot = (2*np.pi)**2 * (self.k @ self.k.T)
        # With real even c², cos and sin evolve independently. -div(c² grad)
        # maps positive/negative partners using u[-q]=conj(u[q]).
        self.eigensystems = []
        for sign in (-1, 1):
            stiffness = dot * (medium_coeff(diff) + sign * medium_coeff(plus))
            eig, vec = linalg.eigh(stiffness, check_finite=False)
            if eig.min() <= .1**2:
                raise ValueError('Expected a strictly positive damped-mode frequency')
            self.eigensystems.append((np.sqrt(eig - .1**2), vec))
        us, vs = [], []
        angles = 2*np.pi*(self.k[self.low] @ self.sensor)
        self.sensor_row = np.r_[2*np.cos(angles), -2*np.sin(angles)]
        for n in self.times + self.future:
            h_u, h_v = self.state_maps(n*self.dt)
            if n > self.cut:
                h_u, h_v = self.sensor_row @ h_u, self.sensor_row @ h_v
            us.append(np.atleast_2d(h_u))
            vs.append(np.atleast_2d(h_v))
        mat_u, mat_v = np.vstack(us), np.vstack(vs)
        self.h_low = mat_u[:, np.r_[self.low, self.low+self.modes]]
        self.h_u = mat_u[:, np.r_[self.hu, self.hu+self.modes]]
        self.h_v = mat_v[:, np.r_[self.hv, self.hv+self.modes]]

    def state_maps(self, t):
        u, v = [], []
        for freq, vec in self.eigensystems:
            sine = np.sin(freq*t) / freq
            decay = np.exp(-.1*t)
            u.append((vec[self.low] * (decay*(np.cos(freq*t) + .1*sine))) @ vec.T)
            v.append((vec[self.low] * (decay*sine)) @ vec.T)
        return linalg.block_diag(*u), linalg.block_diag(*v)

    def group(self, rng):
        x, y = self.xx, self.yy
        bg = ndimage.gaussian_filter(rng.normal(size=x.shape), np.array([.06,.03])*self.grid, mode='wrap')
        field = .2 * bg / bg.std()
        mask = np.zeros_like(x, dtype=bool)
        for _ in range(18):
            cx, cy = rng.random(2)
            dx, dy = (x-cx+.5)%1-.5, (y-cy+.5)%1-.5
            length, width = rng.uniform(.08,.20,2)
            theta = rng.uniform(0,2*np.pi)
            ax = (dx*np.cos(theta) + dy*np.sin(theta))/length
            ay = (-dx*np.sin(theta) + dy*np.cos(theta))/width
            typ = rng.integers(3)
            if typ == 0:
                inside = (abs(ax) < .5) & (abs(ay) < .5)
            elif typ == 1:
                inside = (ay > -.5) & (ay < .5) & (abs(ax) < .5*(.5-ay))
            else:
                inside = ax*ax + ay*ay < .25
            field[inside] = rng.uniform(-3,3)
            mask |= inside
        blurred = ndimage.gaussian_filter(field, self.grid*2/128, mode='wrap')
        f = np.fft.fft2(blurred)/self.grid**2
        kx, ky = self.k[self.low].T
        coeff = f[kx,ky]
        u0 = np.r_[coeff.real, coeff.imag]
        return u0, mask

    def displacement_factor(self, mask):
        k = self.k[self.hu]
        m = np.fft.fft2(mask)/mask.size
        diff = k[:,None,:] - k[None,:,:]
        plus = k[:,None,:] + k[None,:,:]
        minus_coef = m[diff[...,0],diff[...,1]]
        plus_coef = m[plus[...,0],plus[...,1]]
        a, b = minus_coef + plus_coef, minus_coef - plus_coef
        # The unmasked band field has expected spatial mean square 3.3 squared.
        return 3.3/(2*np.sqrt(len(k))) * np.block([[a.real,-b.imag],[a.imag,b.real]])

    def kick_factor(self, centers):
        # One real column per independent unit-normal kick strength.
        phase = 2*np.pi*(self.kicks_k @ centers.T)
        c = (165*self.kick_kernel[:,None]) * np.exp(-1j*phase)
        return np.vstack((c.real,c.imag))

    def kicks(self, rng, n):
        center = rng.random((n,3,2))
        strengths = rng.normal(0,165,size=(n,3))
        phase = 2*np.pi*(center @ self.kicks_k.T)
        c = (strengths[:,:,None] * np.exp(-1j*phase)).sum(axis=1) * self.kick_kernel
        return np.column_stack((c.real,c.imag))

    def slices(self, n):
        return slice(self.past_size-n*self.n_obs,self.past_size), slice(self.past_size,None)
