# Target ulab-numerical: reductions, statistics, comparisons and reorderings with axis handling
# (code/numpy/numerical.c, compare.c, transform.c, stats.c, code/ulab_tools.c).
from ulab import numpy as np
import fz


def ax(r):
    k = r.u8() % 6
    return None if k == 5 else k - 2


def F(name, kind):
    def f(r):
        fn = getattr(np, name)
        x = r.array()
        if kind == 0:
            return fn(x)
        if kind == 1:
            return fn(x, axis=ax(r))
        if kind == 2:
            return fn(x, axis=ax(r), keepdims=bool(r.u8() & 1))
        if kind == 3:
            return fn(x, r.arg())
        return fn(x, r.i16(), axis=ax(r))
    return f


S = [F(n, 2) for n in ('sum', 'mean', 'std', 'min', 'max', 'argmin', 'argmax', 'all', 'any')]
S += [F(n, 1) for n in ('median', 'sort', 'argsort', 'flip', 'cumsum')]
S += [F(n, 0) for n in ('sort_complex', 'trace', 'bincount', 'nonzero', 'size', 'isfinite', 'isinf')]
S += [F(n, 3) for n in ('maximum', 'minimum', 'equal', 'not_equal')]
S += [F('roll', 4), F('delete', 4)]
S += [
    lambda r: np.std(r.array(), axis=ax(r), ddof=r.u8() % 4),
    lambda r: np.diff(r.array(), n=r.u8() % 5, axis=ax(r)),
    lambda r: np.take(r.array(), r.array(maxdim=1, dtype=np.uint8), axis=ax(r)),
    lambda r: np.compress(r.array(maxdim=1), r.array(), axis=ax(r)),
    lambda r: np.where(r.array(), r.arg(), r.arg()),
    lambda r: np.clip(r.array(), r.arg(), r.arg()),
    lambda r: np.bincount(r.array(maxdim=1, dtype=np.uint8), weights=r.array(maxdim=1), minlength=r.u8()),
    lambda r: np.argsort(r.array(), axis=ax(r)),
]

fz.run(S, fz.R(fz.data()))
