import time
import numpy as np

for n in [100, 500, 1000, 5000, 10000]:
    np.random.seed(1) # This makes sure the matrix is the same as the distributed to test if the calculation is right
    A = np.random.randint(1, 10, (n, n)).astype("<f8") # same type as distributed
    B = np.random.randint(1, 10, (n, n)).astype("<f8")

    t0 = time.time()
    C = A @ B
    t1 = time.time()
    print(f"{n}x{n} | Non-Distributed Time: {t1 - t0}s")
