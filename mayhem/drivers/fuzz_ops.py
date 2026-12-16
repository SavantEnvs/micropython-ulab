# Target ulab-ops: ndarray binary/in-place/unary operators with broadcasting and upcasting
# (code/ndarray.c ndarray_binary_op, code/ndarray_operators.c, code/numpy/bitwise.c).
from ulab import numpy as np
import fz


def iop(k):
    def f(a, b):
        if k == 0:
            a += b
        elif k == 1:
            a -= b
        elif k == 2:
            a *= b
        elif k == 3:
            a /= b
        elif k == 4:
            a %= b
        elif k == 5:
            a **= b
        elif k == 6:
            a //= b
        elif k == 7:
            a &= b
        elif k == 8:
            a |= b
        elif k == 9:
            a ^= b
        elif k == 10:
            a <<= b
        else:
            a >>= b
        return a
    return f


BIN = [
    lambda a, b: a + b, lambda a, b: a - b, lambda a, b: a * b, lambda a, b: a / b,
    lambda a, b: a % b, lambda a, b: a ** b, lambda a, b: a // b, lambda a, b: a < b,
    lambda a, b: a <= b, lambda a, b: a > b, lambda a, b: a >= b, lambda a, b: a == b,
    lambda a, b: a != b, lambda a, b: a & b, lambda a, b: a | b, lambda a, b: a ^ b,
    lambda a, b: a << b, lambda a, b: a >> b,
    lambda a, b: np.bitwise_and(a, b), lambda a, b: np.bitwise_or(a, b),
    lambda a, b: np.bitwise_xor(a, b), lambda a, b: np.left_shift(a, b),
    lambda a, b: np.right_shift(a, b),
] + [iop(k) for k in range(12)]
UN = [lambda a: -a, lambda a: +a, lambda a: abs(a), lambda a: ~a, lambda a: len(a), lambda a: bool(a)]


def binop(r):
    f = BIN[r.u8() % len(BIN)]
    a = r.arg()
    b = r.arg()
    return f(a, b)


def unop(r):
    return UN[r.u8() % len(UN)](r.array())


fz.run([binop, binop, binop, unop], fz.R(fz.data()))
