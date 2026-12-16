# Target ulab-index: ndarray subscription and slice assignment (views, boolean/int/tuple/slice
# indices, code/ndarray.c), properties and methods (code/ndarray_properties.c), iteration and printing.
from ulab import numpy as np
import fz

st = {'a': None}


def idx1(r):
    k = r.u8() % 5
    if k == 0:
        return r.i16() % 16 - 8
    if k == 1:
        return slice(r.u8() % 12 - 6 if r.u8() & 1 else None, r.u8() % 12 - 6 if r.u8() & 1 else None,
                     (r.u8() % 8 - 4) or None)
    if k == 2:
        return Ellipsis
    if k == 3:
        return r.array(maxdim=1, dtype=np.bool)
    return r.array(maxdim=1, dtype=np.uint8)


def index(r):
    n = r.u8() % 6
    if n == 0:
        return idx1(r)
    return tuple(idx1(r) for _ in range(n))


def new(r):
    st['a'] = r.array()


def a():
    return st['a']


def get(r):
    v = a()[index(r)]
    st['a'] = v if r.u8() & 1 else st['a']
    return v


def put(r):
    a()[index(r)] = r.arg()


def setprint(r):
    np.set_printoptions(threshold=r.u8() % 20, edgeitems=r.u8() % 5)
    return np.get_printoptions()


M = [
    new, get, get, put, put, setprint,
    lambda r: a().reshape(r.shape()),
    lambda r: a().transpose(),
    lambda r: a().T,
    lambda r: a().flatten(order='C' if r.u8() & 1 else 'F'),
    lambda r: a().copy(),
    lambda r: a().byteswap(inplace=bool(r.u8() & 1)),
    lambda r: a().tobytes(),
    lambda r: a().tolist(),
    lambda r: a().sort(axis=r.u8() % 6 - 2),
    lambda r: a().real,
    lambda r: a().imag,
    lambda r: (a().shape, a().size, a().itemsize, a().ndim, a().strides, a().dtype),
    lambda r: [x for x in a()],
    lambda r: list(a().flat),
    lambda r: str(a()),
    lambda r: a().view(r.dtype()) if hasattr(a(), 'view') else None,
]

fz.run(M, fz.R(fz.data()), rounds=24)
