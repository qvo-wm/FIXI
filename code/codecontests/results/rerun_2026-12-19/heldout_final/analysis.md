# FIXI analysis: run `data_heldout` (300 test programs)

## 1. Rewriting quality

| Method | passed V | mean LM-CC | Δ LM-CC vs original (mean / median) | LM-CC lower than original | lines (mean) |
|---|---|---|---|---|---|
| M0 original | 0% | 32.62 | +0.00 / +0.00 | 0% | 26.7 |
| M1 readability prompt | 20% | 32.30 | -0.32 / +0.00 | 13% | 26.4 |
| M2 LM-CC prompt | 14% | 32.23 | -0.39 / +0.00 | 7% | 26.3 |
| base 1.5B, FIXI prompt | 20% | 32.29 | -0.33 / +0.00 | 11% | 26.4 |
| M3 FIXI (SFT) | 39% | 31.55 | -1.07 / +0.00 | 21% | 25.9 |
| M4 FIXI (SFT+DPO) | 10% | 31.91 | -0.71 / +0.00 | 9% | 26.0 |
| best-of-4 low LM-CC | 98% | 29.30 | -3.31 / -1.60 | 65% | 24.6 |
| best-of-4 high LM-CC | 91% | 42.88 | +10.26 / +10.20 | 5% | 35.5 |

Why FIXI rewrites were rejected by V (test set): {'ok': 117, 'tests': 167, 'parse': 2, 'unchanged': 6, 'differential': 3, 'slow': 5}

Why FIXI+DPO rewrites were rejected by V (test set): {'tests': 255, 'ok': 29, 'parse': 9, 'slow': 6, 'differential': 1}

## 2. Reader accuracy and odds ratios vs the original (GEE logistic, clustered by program)


### output prediction

| Method | acc deepseek67b | acc llama8b | acc qwen7b | OR pooled [95% CI] | p |
|---|---|---|---|---|---|
| M0 original | 0.129 | 0.187 | 0.328 | reference | |
| M1 readability prompt | 0.131 | 0.197 | 0.336 | 1.04 [0.99, 1.08] | 0.086 |
| M2 LM-CC prompt | 0.133 | 0.193 | 0.334 | 1.03 [0.99, 1.07] | 0.109 |
| base 1.5B, FIXI prompt | 0.131 | 0.189 | 0.325 | 1.00 [0.96, 1.04] | 1.000 |
| M3 FIXI (SFT) | 0.129 | 0.188 | 0.318 | 0.98 [0.93, 1.04] | 0.512 |
| M4 FIXI (SFT+DPO) | 0.134 | 0.184 | 0.332 | 1.01 [0.99, 1.03] | 0.425 |
| best-of-4 low LM-CC | 0.136 | 0.203 | 0.311 | 1.01 [0.93, 1.10] | 0.792 |
| best-of-4 high LM-CC | 0.124 | 0.196 | 0.316 | 0.98 [0.91, 1.06] | 0.653 |

Low vs high LM-CC variant (same generator, both valid): OR 1.03 [0.94, 1.12], p = 0.521

### bug fixing

| Method | acc deepseek67b | acc llama8b | acc qwen7b | OR pooled [95% CI] | p |
|---|---|---|---|---|---|
| M0 original | 0.203 | 0.260 | 0.309 | reference | |
| M1 readability prompt | 0.207 | 0.258 | 0.303 | 0.99 [0.95, 1.04] | 0.770 |
| M2 LM-CC prompt | 0.207 | 0.269 | 0.308 | 1.03 [0.98, 1.07] | 0.252 |
| base 1.5B, FIXI prompt | 0.204 | 0.250 | 0.308 | 0.99 [0.94, 1.04] | 0.624 |
| M3 FIXI (SFT) | 0.215 | 0.265 | 0.314 | 1.06 [0.98, 1.14] | 0.132 |
| M4 FIXI (SFT+DPO) | 0.207 | 0.255 | 0.304 | 0.99 [0.96, 1.03] | 0.687 |
| best-of-4 low LM-CC | 0.227 | 0.272 | 0.316 | 1.11 [0.98, 1.25] | 0.093 |
| best-of-4 high LM-CC | 0.225 | 0.265 | 0.278 | 1.00 [0.88, 1.14] | 0.960 |

Low vs high LM-CC variant (same generator, both valid): OR 1.10 [0.97, 1.25], p = 0.146

## 2b. Only programs the method actually rewrote (the gate kept the rewrite)

When a rewrite fails V the original is used, which pulls every method's effect toward zero. Here each method is compared with the original only on the programs it changed (paired by program, accuracy averaged over readers).

| Method | task | programs changed | accuracy original | accuracy rewrite | difference | Wilcoxon p |
|---|---|---|---|---|---|---|
| M1 readability prompt | output prediction | 61 | 0.251 | 0.281 | +0.030 | 0.106 |
| M2 LM-CC prompt | output prediction | 42 | 0.316 | 0.351 | +0.035 | 0.161 |
| base 1.5B, FIXI prompt | output prediction | 60 | 0.276 | 0.274 | -0.001 | 0.778 |
| M3 FIXI (SFT) | output prediction | 117 | 0.253 | 0.244 | -0.009 | 0.286 |
| M4 FIXI (SFT+DPO) | output prediction | 29 | 0.453 | 0.467 | +0.014 | 0.628 |
| best-of-4 low LM-CC | output prediction | 294 | 0.217 | 0.218 | +0.002 | 0.729 |
| best-of-4 high LM-CC | output prediction | 272 | 0.221 | 0.218 | -0.003 | 0.711 |
| M1 readability prompt | bug fixing | 59 | 0.302 | 0.298 | -0.004 | 0.820 |
| M2 LM-CC prompt | bug fixing | 39 | 0.353 | 0.385 | +0.031 | 0.384 |
| base 1.5B, FIXI prompt | bug fixing | 57 | 0.367 | 0.354 | -0.014 | 0.434 |
| M3 FIXI (SFT) | bug fixing | 114 | 0.297 | 0.323 | +0.026 | 0.200 |
| M4 FIXI (SFT+DPO) | bug fixing | 24 | 0.461 | 0.451 | -0.009 | 0.780 |
| best-of-4 low LM-CC | bug fixing | 282 | 0.256 | 0.277 | +0.021 | 0.102 |
| best-of-4 high LM-CC | bug fixing | 262 | 0.264 | 0.265 | +0.001 | 0.837 |

## 3. Does a bigger LM-CC drop go with a bigger accuracy gain?

Each point is one rewritten version (passed V) of one program; x = LM-CC(version) − LM-CC(original), y = accuracy(version) − accuracy(original), averaged over readers. Negative rho = lower LM-CC goes with higher accuracy.

- output prediction: Spearman rho = -0.051 (p = 0.13, n = 875 versions)
- bug fixing: Spearman rho = -0.064 (p = 0.0637, n = 837 versions)

## 3b. LM-CC and accuracy: between programs vs within a program

Between: one point per program (original version): is a program with higher LM-CC harder? Within: all versions of all programs, after subtracting each program's own mean LM-CC and mean accuracy (a fixed-effects view): does changing a program's LM-CC change its accuracy?

| Task | between programs rho (p, n) | within programs rho (p, n) |
|---|---|---|
| output prediction | -0.318 (p = 1.8e-08, n = 300) | -0.055 (p = 0.0081, n = 2336) |
| bug fixing | -0.272 (p = 2.2e-06, n = 293) | -0.028 (p = 0.18, n = 2250) |

## 4. Where does FIXI help? (FIXI − original accuracy, mean over readers, by thirds)

| Split by | third | programs | output prediction | bug fixing |
|---|---|---|---|---|
| original LM-CC | low | 103 | -0.007 | +0.004 |
| original LM-CC | mid | 97 | -0.010 | +0.006 |
| original LM-CC | high | 100 | +0.007 | +0.013 |
| original length (lines) | low | 110 | -0.005 | +0.014 |
| original length (lines) | mid | 94 | -0.008 | +0.005 |
| original length (lines) | high | 96 | +0.004 | +0.004 |
| difficulty (CodeContests) | low | 117 | -0.007 | +0.002 |
| difficulty (CodeContests) | mid | 107 | -0.003 | +0.015 |
| difficulty (CodeContests) | high | 76 | +0.003 | +0.006 |

## 5. Rewrite styles of the 14B generator (all generated variants)

| Style | passed V | Δ LM-CC vs original (median, valid only) | LM-CC lower than original | best variant of its program |
|---|---|---|---|---|
| names | 85% | +0.00 | 28% | 114 of 294 |
| control | 69% | -2.30 | 69% | 128 of 294 |
| helper | 76% | +11.60 | 7% | 9 of 294 |
| combined | 74% | +3.80 | 33% | 43 of 294 |

## 6. Examples: largest LM-CC drops by FIXI (both versions pass all tests)

### test/183_A: LM-CC 60.6 → 16.6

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


def count_unique_points(n):
    a, b = 1, 1
    for _ in range(n):
        s = sys.stdin.readline().strip()
        if s in {"UR", "DL"}:
            a += 1
        elif s in {"UL", "DR"}:
            b += 1
        elif s == "ULDR":
            a += 1
            b += 1
    return a * b


n = int(sys.stdin.readline())
print(count_unique_points(n))
```
### test/678_A: LM-CC 40.0 → 5.4

Original:
```python
def p1():
    l = [int(i) for i in input().split()]
    c = [0]
    for i in range(5):
        if l.count(l[i]) == 2:
            c.append(2 * l[i])
        if l.count(l[i]) >= 3:
            c.append(3 * l[i])
    print(sum(l) - max(c))


def p2():
    n, k = [int(i) for i in input().split()]
    print(int((n // k + 1) * k))


def p3():
    n = int(input())
    l = [int(i) for i in input().split()]
    i = 0
    t = 0
    f = 1
    while t < 90 and f == 1:
        t = t + 15
        if i < n:
            if l[i] > t:
                f = 0
            else:
                t = l[i]
        i = i + 1
    print(min(90, t))


p2()
```
FIXI:
```python
def calculate_smallest_divisible(n, k):
    return ((n // k) + 1) * k


def main():
    n, k = map(int, input().split())
    result = calculate_smallest_divisible(n, k)
    print(result)


main()
```

## 7. Reader error analysis (wrong answers)

| Reader | task | wrong | cut off at the token limit | no final code block |
|---|---|---|---|---|
| deepseek67b | output prediction | 10402 | 2% | 37% |
| deepseek67b | bug fixing | 5281 | 0% | 0% |
| llama8b | output prediction | 9671 | 6% | 5% |
| llama8b | bug fixing | 4947 | 0% | 1% |
| qwen7b | output prediction | 8080 | 6% | 6% |
| qwen7b | bug fixing | 4657 | 1% | 0% |
