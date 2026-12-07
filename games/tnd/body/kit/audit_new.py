import sys, numpy as np
sys.path.insert(0, "src")
import newbody, audit2
skel, M = newbody.install(sys.argv[1])
audit2.report(skel, M, "the new body, corrected")
