# Target ulab-create: array construction (code/numpy/create.c, code/ndarray.c ndarray_from_tuple /
# ndarray_new_dense_ndarray size checks). Shape values and start/stop/step are taken from the input
# unbounded (nan/inf and huge sizes included); MicroPython's heap limit turns big ones into MemoryError.
from ulab import numpy as np
import fz


def shp(r):
    k = r.u8() % 3
    if k == 0:
        return r.i16()
    if k == 1:
        return tuple(r.i16() for _ in range(r.u8() % 6))
    return tuple(r.u8() % 8 for _ in range(r.u8() % 6))


def num(r):
    k = r.u8() % 3
    if k == 0:
        return r.f64()
    if k == 1:
        return r.i16()
    return r.u8() % 16


S = [
    lambda r: np.zeros(shp(r), dtype=r.dtype()),
    lambda r: np.ones(shp(r), dtype=r.dtype()),
    lambda r: np.empty(shp(r)),
    lambda r: np.full(shp(r), r.scalar(), dtype=r.dtype()),
    lambda r: np.eye(r.i16(), M=r.i16(), k=r.i16(), dtype=r.dtype()),
    lambda r: np.diag(r.array(), k=r.i16()),
    lambda r: np.arange(num(r)),
    lambda r: np.arange(num(r), num(r)),
    lambda r: np.arange(num(r), num(r), num(r), dtype=r.dtype()),
    lambda r: np.linspace(num(r), num(r), num=r.i16(), endpoint=bool(r.u8() & 1), retstep=bool(r.u8() & 1), dtype=r.dtype()),
    lambda r: np.logspace(num(r), num(r), num=r.i16(), base=num(r), endpoint=bool(r.u8() & 1), dtype=r.dtype()),
    lambda r: np.concatenate((r.array(), r.array()), axis=r.u8() % 6 - 2),
    lambda r: np.concatenate((r.array(), r.array(), r.array())),
    lambda r: np.meshgrid(r.array(), r.array()),
    lambda r: np.frombuffer(r.take(r.u8()), dtype=r.dtype(), count=r.i16(), offset=r.i16()),
    lambda r: np.asarray(r.array(), dtype=r.dtype()),
    lambda r: np.array(r.array(), dtype=r.dtype()),
    lambda r: np.array([[r.scalar() for _ in range(r.u8() % 4)] for _ in range(r.u8() % 4)], dtype=r.dtype()),
    lambda r: np.array(r.array().tolist()),
    lambda r: np.array(bytearray(r.take(r.u8() % 32)), dtype=r.dtype()),
    lambda r: r.array().reshape(shp(r)),
    lambda r: r.array().astype(r.dtype()) if hasattr(np.ndarray, 'astype') else None,
]

fz.run(S, fz.R(fz.data()))
