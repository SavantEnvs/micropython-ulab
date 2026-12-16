# Target ulab-load: np.load() (.npy reader, code/numpy/io/io.c io_load) on the fuzz file.
import sys
from ulab import numpy as np
try:
    a = np.load(sys.argv[1])
    print(a.shape, a.dtype)
    print(a)
    a.tobytes()
    np.sum(a)
except Exception as e:
    print(type(e).__name__)
