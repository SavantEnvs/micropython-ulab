# Target ulab-fft: np.fft.fft/ifft (code/numpy/fft/fft.c, fft_tools.c), utils.spectrogram and the
# utils.from_*_buffer converters (code/utils/utils.c).
from ulab import numpy as np
from ulab import utils
import fz


def vec(r):
    return r.array(maxdim=1, maxlen=70)


def conv(name):
    def f(r):
        kw = {}
        o = r.u8()
        if o & 1:
            kw['count'] = r.i16()
        if o & 2:
            kw['offset'] = r.i16()
        if o & 4:
            kw['out'] = vec(r)
        if o & 8:
            kw['byteswap'] = bool(r.u8() & 1)
        return getattr(utils, name)(r.take(r.u8()), **kw)
    return f


def spec(r):
    kw = {}
    o = r.u8()
    if o & 1:
        kw['scratchpad'] = vec(r)
    if o & 2:
        kw['out'] = vec(r)
    if o & 4:
        kw['log'] = bool(r.u8() & 1)
    if o & 8:
        return utils.spectrogram(vec(r), vec(r), **kw)
    return utils.spectrogram(vec(r), **kw)


S = [
    lambda r: np.fft.fft(vec(r)),
    lambda r: np.fft.fft(vec(r), vec(r)),
    lambda r: np.fft.ifft(vec(r)),
    lambda r: np.fft.ifft(vec(r), vec(r)),
    spec, spec,
] + [conv(n) for n in ('from_int16_buffer', 'from_uint16_buffer', 'from_int32_buffer', 'from_uint32_buffer')]

fz.run(S, fz.R(fz.data()))
