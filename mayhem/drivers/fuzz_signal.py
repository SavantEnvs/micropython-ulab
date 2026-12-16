# Target ulab-signal: convolve (code/numpy/filter.c), polyfit/polyval (poly.c), interp/trapz/gradient
# (approx.c), element-wise vector math with out= (vector.c), scipy.signal.sosfilt
# (code/scipy/signal/signal.c), scipy.special and np.vectorize.
from ulab import numpy as np
from ulab import scipy as spy
import fz


def v(r):
    return r.array(maxdim=1, maxlen=12)


def vm(name):
    def f(r):
        fn = getattr(np, name)
        x = r.array()
        if r.u8() & 1:
            return fn(x, out=r.array())
        return fn(x)
    return f


def sp(name):
    return lambda r: getattr(spy.special, name)(r.array())


S = [
    lambda r: np.convolve(v(r), v(r)),
    lambda r: np.polyfit(v(r), v(r), r.u8() % 8),
    lambda r: np.polyfit(v(r), r.u8() % 8),
    lambda r: np.polyval(v(r), r.arg()),
    lambda r: np.interp(v(r), v(r), v(r), left=r.f64(), right=r.f64()),
    lambda r: np.trapz(v(r), v(r)),
    lambda r: np.trapz(v(r), dx=r.f64()),
    lambda r: np.arctan2(r.arg(), r.arg()),
    lambda r: np.around(r.array(), decimals=r.i16()),
    lambda r: spy.signal.sosfilt(r.array(maxdim=2), v(r)),
    lambda r: spy.signal.sosfilt(r.array(maxdim=2), v(r), zi=r.array(maxdim=2)),
    lambda r: np.vectorize(lambda x: x * 2, otypes=r.dtype())(r.array()),
] + [vm(n) for n in ('sin', 'cos', 'tan', 'arcsin', 'arccos', 'arctan', 'sinh', 'cosh', 'tanh',
                     'arcsinh', 'arccosh', 'arctanh', 'exp', 'expm1', 'log', 'log2', 'log10',
                     'sqrt', 'ceil', 'floor', 'degrees', 'radians', 'sinc', 'conjugate', 'real',
                     'imag', 'angle')] + [sp(n) for n in ('erf', 'erfc', 'gamma', 'gammaln')]

fz.run(S, fz.R(fz.data()))
