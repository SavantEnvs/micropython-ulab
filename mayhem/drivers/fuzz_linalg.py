# Target ulab-linalg: np.linalg (code/numpy/linalg/linalg.c, linalg_tools.c), np.dot/cross
# (code/numpy/transform.c, vector.c) and scipy.linalg (code/scipy/linalg/linalg.c).
from ulab import numpy as np
from ulab import scipy as spy
import fz


def mat(r):
    return r.array(maxdim=2, maxlen=6)


def ax(r):
    k = r.u8() % 4
    return None if k == 3 else k - 1


S = [
    lambda r: np.linalg.det(mat(r)),
    lambda r: np.linalg.inv(mat(r)),
    lambda r: np.linalg.eig(mat(r)),
    lambda r: np.linalg.cholesky(mat(r)),
    lambda r: np.linalg.norm(r.array(), axis=ax(r)),
    lambda r: np.linalg.qr(mat(r), mode='complete' if r.u8() & 1 else 'reduced'),
    lambda r: np.dot(r.array(maxdim=2), r.array(maxdim=2)),
    lambda r: np.cross(r.array(maxdim=1), r.array(maxdim=1)),
    lambda r: spy.linalg.solve_triangular(mat(r), r.array(maxdim=2), lower=bool(r.u8() & 1)),
    lambda r: spy.linalg.cho_solve(mat(r), r.array(maxdim=2)),
]

fz.run(S, fz.R(fz.data()))
