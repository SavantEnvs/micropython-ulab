# Shared input decoder for the ulab fuzz drivers (run by the MicroPython+ulab interpreter that
# mayhem/build.sh builds). Each driver reads the fuzz file named by sys.argv[1] and decodes it into
# ulab API calls; past the end of the input every read returns 0, so any byte string is a valid input.
import sys
import struct
from ulab import numpy as np

DTYPES = [np.uint8, np.int8, np.uint16, np.int16, np.float, np.bool, np.complex]
ITEM = {np.uint8: 1, np.int8: 1, np.uint16: 2, np.int16: 2, np.float: 8, np.bool: 1, np.complex: 16}


def data():
    with open(sys.argv[1], 'rb') as f:
        return f.read()


class R:
    def __init__(self, b):
        self.b = b
        self.i = 0

    def left(self):
        return len(self.b) - self.i

    def u8(self):
        if self.i >= len(self.b):
            return 0
        v = self.b[self.i]
        self.i += 1
        return v

    def take(self, n):
        v = self.b[self.i:self.i + n]
        self.i += len(v)
        return v

    def rest(self):
        return self.take(self.left())

    def i16(self):
        v = self.u8() | (self.u8() << 8)
        return v - 65536 if v & 0x8000 else v

    def f64(self):
        b = self.take(8)
        b = b + bytes(8 - len(b))
        return struct.unpack('<d', b)[0]

    def dtype(self):
        return DTYPES[self.u8() % len(DTYPES)]

    def shape(self, maxdim=4, maxlen=6):
        return tuple(self.u8() % maxlen for _ in range(1 + self.u8() % maxdim))

    def scalar(self):
        k = self.u8() % 4
        if k == 0:
            return self.i16()
        if k == 1:
            return self.f64()
        if k == 2:
            return bool(self.u8() & 1)
        return complex(self.f64(), self.f64())

    def array(self, maxdim=4, maxlen=6, dtype=None, shape=None):
        # dtype + shape from the input, then the elements as raw little-endian bytes.
        dt = self.dtype() if dtype is None else dtype
        sh = self.shape(maxdim, maxlen) if shape is None else shape
        n = 1
        for d in sh:
            n *= d
        if n == 0:
            # Zero-size arrays come from np.zeros: reshape() of an empty array is itself buggy
            # (ndim 0 -> ndarray_is_dense reads strides[ULAB_MAX_DIMS]), and would gate every input;
            # it stays reachable through the drivers' explicit reshape steps.
            return np.zeros(sh, dtype=dt)
        if dt == np.complex:
            re = self.array(dtype=np.float, shape=(n,))
            im = self.array(dtype=np.float, shape=(n,))
            a = re + im * 1j
        else:
            raw = np.uint8 if dt == np.bool else dt
            buf = self.take(n * ITEM[dt])
            buf = buf + bytes(n * ITEM[dt] - len(buf))
            a = np.frombuffer(buf, dtype=raw)
            if dt == np.bool:
                a = np.array(a, dtype=np.bool)
        if len(sh) > 1 or (sh and sh[0] != a.size):
            a = a.reshape(sh)
        return a

    def arg(self):
        # an array or a scalar operand
        if self.u8() & 1:
            return self.scalar()
        return self.array()


def run(steps, r, rounds=16):
    # Apply up to `rounds` input-selected steps; ulab reports bad arguments with exceptions, which
    # are expected and swallowed. Crashes, sanitizer reports and hangs are the findings.
    for _ in range(rounds):
        if r.left() <= 0:
            break
        f = steps[r.u8() % len(steps)]
        try:
            res = f(r)
            if res is not None:
                repr(res)
        except Exception:
            pass
