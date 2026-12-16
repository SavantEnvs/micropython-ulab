# Target ulab-script: run the fuzz file as a MicroPython script with ulab imported, so any call
# sequence or keyword combination the structured drivers do not encode is reachable
# (np.random.Generator, scipy.optimize/integrate callbacks, ...).
import sys
from ulab import numpy as np
from ulab import scipy
from ulab import utils
import fz

src = fz.data()
g = {'np': np, 'numpy': np, 'scipy': scipy, 'spy': scipy, 'utils': utils}
try:
    exec(src, g)
except Exception as e:
    print(type(e).__name__)
