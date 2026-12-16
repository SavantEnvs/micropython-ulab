# Target ulab-loadtxt: np.loadtxt() (code/numpy/io/io.c io_loadtxt tokenizer) on the fuzz file. If the
# file starts with a byte >= 0x80, the bytes after it select the keyword options (the file is parsed
# whole either way; skiprows lets the option line be skipped).
import sys
from ulab import numpy as np
import fz

b = fz.data()
r = fz.R(b)
o = r.u8()
if not o & 0x80:
    o = 0
kw = {}
if o & 1:
    kw['delimiter'] = chr(r.u8() % 128)
if o & 2:
    kw['comments'] = chr(r.u8() % 128)
if o & 4:
    kw['skiprows'] = r.u8() % 8
if o & 8:
    kw['max_rows'] = r.u8() % 16
if o & 16:
    kw['usecols'] = tuple(r.u8() % 8 - 2 for _ in range(1 + r.u8() % 4))
if o & 32:
    kw['dtype'] = r.dtype()
try:
    a = np.loadtxt(sys.argv[1], **kw)
    print(a.shape, a)
except Exception as e:
    print(type(e).__name__)
