# FIXI analysis: run `data_heldout` (300 test programs)

## 1. Rewriting quality

| Method | passed V | mean LM-CC | Δ LM-CC vs original (mean / median) | LM-CC lower than original | lines (mean) |
|---|---|---|---|---|---|
| M0 original | 0% | 32.62 | +0.00 / +0.00 | 0% | 26.7 |
| M1 readability prompt | 20% | 32.30 | -0.32 / +0.00 | 13% | 26.4 |
| M2 LM-CC prompt | 14% | 32.23 | -0.39 / +0.00 | 7% | 26.3 |
| base 1.5B, FIXI prompt | 20% | 32.29 | -0.33 / +0.00 | 11% | 26.4 |
| M3 FIXI (SFT) | 42% | 31.38 | -1.24 / +0.00 | 24% | 25.8 |
| best-of-4 low LM-CC | 98% | 29.30 | -3.31 / -1.60 | 65% | 24.6 |
| best-of-4 high LM-CC | 91% | 42.88 | +10.26 / +10.20 | 5% | 35.5 |

Why FIXI rewrites were rejected by V (test set): {'ok': 126, 'unchanged': 44, 'tests': 123, 'differential': 3, 'slow': 4}

## 2. Reader accuracy and odds ratios vs the original (GEE logistic, clustered by program)


### output prediction

| Method | acc deepseek67b | acc llama8b | acc qwen7b | OR pooled [95% CI] | p |
|---|---|---|---|---|---|
| M0 original | 0.116 | 0.178 | 0.322 | reference | |
| M1 readability prompt | 0.122 | 0.182 | 0.332 | 1.04 [1.00, 1.08] | 0.057 |
| M2 LM-CC prompt | 0.116 | 0.180 | 0.326 | 1.01 [0.98, 1.05] | 0.498 |
| base 1.5B, FIXI prompt | 0.123 | 0.178 | 0.319 | 1.01 [0.97, 1.04] | 0.692 |
| M3 FIXI (SFT) | 0.108 | 0.180 | 0.324 | 0.99 [0.94, 1.04] | 0.692 |
| best-of-4 low LM-CC | 0.141 | 0.199 | 0.318 | 1.09 [1.00, 1.18] | 0.038 |
| best-of-4 high LM-CC | 0.128 | 0.188 | 0.316 | 1.03 [0.96, 1.11] | 0.390 |

Low vs high LM-CC variant (same generator, both valid): OR 1.05 [0.97, 1.14], p = 0.188

### bug fixing

| Method | acc deepseek67b | acc llama8b | acc qwen7b | OR pooled [95% CI] | p |
|---|---|---|---|---|---|
| M0 original | 0.204 | 0.268 | 0.314 | reference | |
| M1 readability prompt | 0.209 | 0.265 | 0.301 | 0.98 [0.93, 1.03] | 0.442 |
| M2 LM-CC prompt | 0.209 | 0.276 | 0.310 | 1.02 [0.98, 1.07] | 0.358 |
| base 1.5B, FIXI prompt | 0.200 | 0.255 | 0.312 | 0.97 [0.93, 1.01] | 0.202 |
| M3 FIXI (SFT) | 0.195 | 0.261 | 0.294 | 0.94 [0.87, 1.02] | 0.124 |
| best-of-4 low LM-CC | 0.235 | 0.272 | 0.315 | 1.09 [0.97, 1.22] | 0.132 |
| best-of-4 high LM-CC | 0.224 | 0.256 | 0.295 | 0.99 [0.87, 1.13] | 0.880 |

Low vs high LM-CC variant (same generator, both valid): OR 1.10 [0.97, 1.24], p = 0.142

## 2b. Only programs the method actually rewrote (the gate kept the rewrite)

When a rewrite fails V the original is used, which pulls every method's effect toward zero. Here each method is compared with the original only on the programs it changed (paired by program, accuracy averaged over readers).

| Method | task | programs changed | accuracy original | accuracy rewrite | difference | Wilcoxon p |
|---|---|---|---|---|---|---|
| M1 readability prompt | output prediction | 61 | 0.245 | 0.272 | +0.027 | 0.076 |
| M2 LM-CC prompt | output prediction | 42 | 0.317 | 0.327 | +0.010 | 0.778 |
| base 1.5B, FIXI prompt | output prediction | 60 | 0.261 | 0.264 | +0.003 | 0.850 |
| M3 FIXI (SFT) | output prediction | 126 | 0.229 | 0.225 | -0.004 | 0.511 |
| best-of-4 low LM-CC | output prediction | 294 | 0.207 | 0.220 | +0.014 | 0.024 |
| best-of-4 high LM-CC | output prediction | 272 | 0.209 | 0.215 | +0.006 | 0.328 |
| M1 readability prompt | bug fixing | 59 | 0.317 | 0.302 | -0.015 | 0.749 |
| M2 LM-CC prompt | bug fixing | 39 | 0.369 | 0.392 | +0.023 | 0.640 |
| base 1.5B, FIXI prompt | bug fixing | 57 | 0.375 | 0.349 | -0.026 | 0.125 |
| M3 FIXI (SFT) | bug fixing | 120 | 0.273 | 0.251 | -0.022 | 0.185 |
| best-of-4 low LM-CC | bug fixing | 282 | 0.261 | 0.279 | +0.019 | 0.176 |
| best-of-4 high LM-CC | bug fixing | 262 | 0.269 | 0.267 | -0.001 | 0.895 |

## 3. Does a bigger LM-CC drop go with a bigger accuracy gain?

Each point is one rewritten version (passed V) of one program; x = LM-CC(version) − LM-CC(original), y = accuracy(version) − accuracy(original), averaged over readers. Negative rho = lower LM-CC goes with higher accuracy.

- output prediction: Spearman rho = -0.040 (p = 0.246, n = 855 versions)
- bug fixing: Spearman rho = -0.022 (p = 0.53, n = 819 versions)

## 3b. LM-CC and accuracy: between programs vs within a program

Between: one point per program (original version): is a program with higher LM-CC harder? Within: all versions of all programs, after subtracting each program's own mean LM-CC and mean accuracy (a fixed-effects view): does changing a program's LM-CC change its accuracy?

| Task | between programs rho (p, n) | within programs rho (p, n) |
|---|---|---|
| output prediction | -0.344 (p = 9.2e-10, n = 300) | -0.028 (p = 0.21, n = 2044) |
| bug fixing | -0.289 (p = 4.9e-07, n = 293) | +0.010 (p = 0.67, n = 1974) |

## 4. Where does FIXI help? (FIXI − original accuracy, mean over readers, by thirds)

| Split by | third | programs | output prediction | bug fixing |
|---|---|---|---|---|
| original LM-CC | low | 103 | -0.006 | -0.020 |
| original LM-CC | mid | 97 | +0.000 | -0.007 |
| original LM-CC | high | 100 | +0.001 | -0.009 |
| original length (lines) | low | 110 | -0.005 | -0.023 |
| original length (lines) | mid | 94 | -0.001 | -0.011 |
| original length (lines) | high | 96 | +0.002 | -0.001 |
| difficulty (CodeContests) | low | 117 | -0.002 | -0.030 |
| difficulty (CodeContests) | mid | 107 | -0.001 | +0.005 |
| difficulty (CodeContests) | high | 76 | -0.002 | -0.008 |

## 5. Rewrite styles of the 14B generator (all generated variants)

| Style | passed V | Δ LM-CC vs original (median, valid only) | LM-CC lower than original | best variant of its program |
|---|---|---|---|---|
| names | 85% | +0.00 | 28% | 114 of 294 |
| control | 69% | -2.30 | 69% | 128 of 294 |
| helper | 76% | +11.60 | 7% | 9 of 294 |
| combined | 74% | +3.80 | 33% | 43 of 294 |

## 6. Examples: largest LM-CC drops by FIXI (both versions pass all tests)

### test/183_A: LM-CC 60.6 → 18.2

Original:
```python
import math, sys
from collections import defaultdict, deque
import bisect as bi


def yes():
    print("YES")


def no():
    print("NO")


def I():
    return int(sys.stdin.readline())


def In():
    return map(int, sys.stdin.readline().split())


def Sn():
    return sys.stdin.readline().strip()


def dict(a):
    d = {}
    for x in a:
        if d.get(x, -1) != -1:
            d[x] += 1
        else:
            d[x] = 1
    return d


def find_gt(a, x):
    "Find leftmost value greater than x"
    i = bi.bisect_left(a, x)
    if i != len(a):
        return i
    else:
        return -1


def main():
    try:
        n = I()
        a, b = 1, 1
        for i in range(n):
            s = Sn()
            if s == "UR" or s == "DL":
                a += 1
            if s == "UL" or s == "DR":
                b += 1
            if s == "ULDR":
                a += 1
                b += 1
        print(a * b)
    except:
        pass


M = 998244353
P = 1000000007
if __name__ == "__main__":
    for _ in range(1):
        main()
```
FIXI:
```python
import sys


def count_positions():
    n = int(sys.stdin.readline())
    a, b = 1, 1
    for _ in range(n):
        movement = sys.stdin.readline().strip()
        if movement in ["UR", "DL"]:
            a += 1
        elif movement in ["UL", "DR"]:
            b += 1
        elif movement == "ULDR":
            a += 1
            b += 1
    print(a * b)


if __name__ == "__main__":
    count_positions()
```
### test/1333_C: LM-CC 51.0 → 19.4

Original:
```python
import sys
from functools import lru_cache
from heapq import merge, heapify, heappop, heappush
from math import ceil, floor, gcd, fabs, factorial, fmod, sqrt, inf
from collections import defaultdict as dd, deque, Counter as c
from itertools import combinations as comb, permutations as perm
from bisect import bisect_left as bl, bisect_right as br, bisect

mod = pow(10, 9) + 7
mod2 = 998244353


def data():
    return sys.stdin.readline().strip()


def out(var):
    sys.stdout.write(str(var))


def outln(var):
    sys.stdout.write(str(var) + "\n")


def l():
    return list(sp())


def sl():
    return list(ssp())


def sp():
    return map(int, data().split())


def ssp():
    return map(str, data().split())


def l1d(n, val=0):
    return [val for i in range(n)]


def l2d(n, m, val=0):
    return [l1d(n, val) for j in range(m)]


n = int(data())
arr = l()
arr.insert(0, 0)
s = 0
m = 0
answer = 0
dp = dd(int)
dp[0] = 1
for i in range(1, n + 1):
    s += arr[i]
    if s in dp.keys():
        m = max(m, dp[s])
    dp[s] = i + 1
    answer += i - m
out(answer)
```
FIXI:
```python
import sys

n = int(sys.stdin.readline().strip())
arr = list(map(int, sys.stdin.readline().split()))
arr.insert(0, 0)
s = 0
m = 0
answer = 0
dp = {}
dp[0] = 1
for i in range(1, n + 1):
    s += arr[i]
    if s in dp:
        m = max(m, dp[s])
    dp[s] = i + 1
    answer += i - m
print(answer)
```

## 7. Reader error analysis (wrong answers)

| Reader | task | wrong | cut off at the token limit | no final code block |
|---|---|---|---|---|
| deepseek67b | output prediction | 9195 | 2% | 36% |
| deepseek67b | bug fixing | 4626 | 0% | 0% |
| llama8b | output prediction | 8548 | 6% | 5% |
| llama8b | bug fixing | 4311 | 0% | 1% |
| qwen7b | output prediction | 7097 | 6% | 6% |
| qwen7b | bug fixing | 4070 | 1% | 0% |
