# FIXI analysis: run `data_large` (72 test programs)

## 1. Rewriting quality

| Method | passed V | mean LM-CC | Δ LM-CC vs original (mean / median) | LM-CC lower than original | lines (mean) |
|---|---|---|---|---|---|
| M0 original | 0% | 39.57 | +0.00 / +0.00 | 0% | 30.7 |
| M1 readability prompt | 19% | 39.69 | +0.12 / +0.00 | 11% | 30.4 |
| M2 LM-CC prompt | 22% | 39.35 | -0.22 / +0.00 | 14% | 30.7 |
| base 1.5B, FIXI prompt | 21% | 39.80 | +0.23 / +0.00 | 11% | 31.0 |
| M3 FIXI (SFT) | 50% | 37.87 | -1.70 / +0.00 | 35% | 29.5 |
| best-of-4 low LM-CC | 100% | 35.03 | -4.54 / -2.60 | 68% | 28.2 |
| best-of-4 high LM-CC | 89% | 47.25 | +7.68 / +7.40 | 8% | 36.8 |

Why FIXI rewrites were rejected by V (test set): {'tests': 28, 'ok': 36, 'unchanged': 8}

## 2. Reader accuracy and odds ratios vs the original (GEE logistic, clustered by program)


### output prediction

| Method | acc deepseek67b | acc llama8b | acc qwen7b | OR pooled [95% CI] | p |
|---|---|---|---|---|---|
| M0 original | 0.094 | 0.105 | 0.211 | reference | |
| M1 readability prompt | 0.091 | 0.123 | 0.199 | 1.01 [0.91, 1.12] | 0.877 |
| M2 LM-CC prompt | 0.091 | 0.123 | 0.165 | 0.91 [0.81, 1.03] | 0.124 |
| base 1.5B, FIXI prompt | 0.091 | 0.131 | 0.199 | 1.03 [0.93, 1.15] | 0.533 |
| M3 FIXI (SFT) | 0.080 | 0.117 | 0.208 | 0.98 [0.87, 1.11] | 0.788 |
| best-of-4 low LM-CC | 0.074 | 0.131 | 0.214 | 1.02 [0.88, 1.19] | 0.747 |
| best-of-4 high LM-CC | 0.080 | 0.108 | 0.188 | 0.90 [0.76, 1.07] | 0.229 |

Low vs high LM-CC variant (same generator, both valid): OR 1.14 [0.97, 1.34], p = 0.123

### bug fixing

| Method | acc deepseek67b | acc llama8b | acc qwen7b | OR pooled [95% CI] | p |
|---|---|---|---|---|---|
| M0 original | 0.157 | 0.250 | 0.198 | reference | |
| M1 readability prompt | 0.146 | 0.251 | 0.240 | 1.06 [0.90, 1.25] | 0.468 |
| M2 LM-CC prompt | 0.163 | 0.233 | 0.238 | 1.06 [0.87, 1.29] | 0.555 |
| base 1.5B, FIXI prompt | 0.129 | 0.251 | 0.228 | 1.00 [0.85, 1.18] | 0.997 |
| M3 FIXI (SFT) | 0.149 | 0.218 | 0.207 | 0.95 [0.79, 1.14] | 0.580 |
| best-of-4 low LM-CC | 0.168 | 0.272 | 0.214 | 1.10 [0.85, 1.42] | 0.488 |
| best-of-4 high LM-CC | 0.166 | 0.269 | 0.206 | 1.06 [0.76, 1.48] | 0.733 |

Low vs high LM-CC variant (same generator, both valid): OR 1.03 [0.77, 1.38], p = 0.830

## 2b. Only programs the method actually rewrote (the gate kept the rewrite)

When a rewrite fails V the original is used, which pulls every method's effect toward zero. Here each method is compared with the original only on the programs it changed (paired by program, accuracy averaged over readers).

| Method | task | programs changed | accuracy original | accuracy rewrite | difference | Wilcoxon p |
|---|---|---|---|---|---|---|
| M1 readability prompt | output prediction | 14 | 0.138 | 0.148 | +0.010 | 0.854 |
| M2 LM-CC prompt | output prediction | 16 | 0.133 | 0.117 | -0.017 | 0.371 |
| base 1.5B, FIXI prompt | output prediction | 15 | 0.093 | 0.111 | +0.018 | 0.357 |
| M3 FIXI (SFT) | output prediction | 36 | 0.124 | 0.120 | -0.004 | 0.977 |
| best-of-4 low LM-CC | output prediction | 72 | 0.133 | 0.136 | +0.003 | 0.573 |
| best-of-4 high LM-CC | output prediction | 64 | 0.137 | 0.127 | -0.010 | 0.915 |
| M1 readability prompt | bug fixing | 10 | 0.233 | 0.172 | -0.061 | 0.641 |
| M2 LM-CC prompt | bug fixing | 14 | 0.254 | 0.214 | -0.040 | 0.550 |
| base 1.5B, FIXI prompt | bug fixing | 11 | 0.283 | 0.121 | -0.162 | 0.148 |
| M3 FIXI (SFT) | bug fixing | 30 | 0.226 | 0.196 | -0.030 | 0.777 |
| best-of-4 low LM-CC | bug fixing | 61 | 0.207 | 0.228 | +0.021 | 0.667 |
| best-of-4 high LM-CC | bug fixing | 54 | 0.209 | 0.210 | +0.001 | 0.912 |

## 3. Does a bigger LM-CC drop go with a bigger accuracy gain?

Each point is one rewritten version (passed V) of one program; x = LM-CC(version) − LM-CC(original), y = accuracy(version) − accuracy(original), averaged over readers. Negative rho = lower LM-CC goes with higher accuracy.

- output prediction: Spearman rho = -0.022 (p = 0.742, n = 217 versions)
- bug fixing: Spearman rho = -0.140 (p = 0.0606, n = 180 versions)

## 3b. LM-CC and accuracy: between programs vs within a program

Between: one point per program (original version): is a program with higher LM-CC harder? Within: all versions of all programs, after subtracting each program's own mean LM-CC and mean accuracy (a fixed-effects view): does changing a program's LM-CC change its accuracy?

| Task | between programs rho (p, n) | within programs rho (p, n) |
|---|---|---|
| output prediction | -0.303 (p = 0.0097, n = 72) | -0.025 (p = 0.58, n = 497) |
| bug fixing | -0.155 (p = 0.23, n = 61) | -0.108 (p = 0.026, n = 422) |

## 4. Where does FIXI help? (FIXI − original accuracy, mean over readers, by thirds)

| Split by | third | programs | output prediction | bug fixing |
|---|---|---|---|---|
| original LM-CC | low | 24 | -0.029 | +0.034 |
| original LM-CC | mid | 24 | +0.011 | -0.062 |
| original LM-CC | high | 24 | +0.011 | +0.015 |
| original length (lines) | low | 24 | -0.023 | +0.025 |
| original length (lines) | mid | 25 | +0.014 | -0.035 |
| original length (lines) | high | 23 | +0.003 | -0.010 |
| difficulty (CodeContests) | low | 27 | -0.015 | -0.009 |
| difficulty (CodeContests) | mid | 28 | +0.005 | -0.009 |
| difficulty (CodeContests) | high | 17 | +0.008 | -0.016 |

## 5. Rewrite styles of the 14B generator (all generated variants)

| Style | passed V | Δ LM-CC vs original (median, valid only) | LM-CC lower than original | best variant of its program |
|---|---|---|---|---|
| names | 85% | +0.00 | 26% | 564 of 1553 |
| control | 71% | -2.20 | 69% | 732 of 1553 |
| helper | 76% | +11.50 | 6% | 35 of 1553 |
| combined | 71% | +3.20 | 32% | 222 of 1553 |

## 6. Examples: largest LM-CC drops by FIXI (both versions pass all tests)

### test/1581_A: LM-CC 51.0 → 29.0

Original:
```python
import sys

pl = 1
sys.setrecursionlimit(10**5)
if pl:
    input = sys.stdin.readline
else:
    sys.stdin = open("input.txt", "r")
    sys.stdout = open("outpt.txt", "w")


def li():
    return [int(xxx) for xxx in input().split()]


def fi():
    return int(input())


def si():
    return list(input().rstrip())


def mi():
    return map(int, input().split())


def ff():
    sys.stdout.flush()


def google(tc, *ans):
    print("Case #" + str(tc) + ":", *ans)


def bits(i, n):
    p = bin(i)[2:]
    return (n - len(p)) * "0" + p


t = fi()
f = t
mod = 10**9 + 7


def check(a):
    p = 0
    for i in range(len(a) - 1):
        if a[i] < a[i + 1]:
            p += 1
    return p >= n


fa = [1] * (3 * 10**5 + 2)
for i in range(1, 3 * 10**5 + 1):
    fa[i] = i * fa[i - 1] % mod
while t:
    t -= 1
    n = fi()
    print((n * fa[2 * n - 1]) % mod)
```
FIXI:
```python
import sys

pl = 1
sys.setrecursionlimit(10**5)
if pl:
    input = sys.stdin.readline
else:
    sys.stdin = open("input.txt", "r")
    sys.stdout = open("output.txt", "w")


def read_ints():
    return [int(xxx) for xxx in input().split()]


def calculate_permutations(n):
    if n == 1:
        return 1
    factorial = [1] * (3 * 10**5 + 2)
    for i in range(1, 3 * 10**5 + 1):
        factorial[i] = i * factorial[i - 1] % 1000000007
    return (n * factorial[2 * n - 1]) % 1000000007


t = read_ints()[0]
for _ in range(t):
    n = read_ints()[0]
    result = calculate_permutations(n)
    print(result)
```
### test/1617_C: LM-CC 48.8 → 36.2

Original:
```python
import math

x = int(input())
for i in range(x):
    y = int(input())
    a = input().split()
    for k in range(y):
        a[k] = int(a[k])
    d = dict()
    res = []
    for kk in a:
        if kk >= 1 and kk <= y:
            if kk not in d:
                d[kk] = 1
            else:
                res.append(kk)
        else:
            res.append(kk)
    res.sort()
    m = []
    for jj in range(1, y + 1):
        if jj not in d:
            m.append(jj)
    m.sort()
    ans = 0
    flag = True
    for ll in range(len(m)):
        if m[ll] * 2 < res[ll]:
            ans += 1
        else:
            flag = False
            break
    if flag:
        print(ans)
    else:
        print(-1)
```
FIXI:
```python
import math

x = int(input())
for _ in range(x):
    y = int(input())
    a = list(map(int, input().split()))
    d = {}
    res = []
    for num in a:
        if 1 <= num <= y and num not in d:
            d[num] = 1
        elif 1 <= num <= y:
            res.append(num)
        else:
            res.append(num)
    res.sort()
    m = [i for i in range(1, y + 1) if i not in d]
    m.sort()
    ans = 0
    for i in range(len(m)):
        if m[i] * 2 < res[i]:
            ans += 1
        else:
            break
    print(ans if ans == len(m) else -1)
```

## 7. Reader error analysis (wrong answers)

| Reader | task | wrong | cut off at the token limit | no final code block |
|---|---|---|---|---|
| deepseek67b | output prediction | 2246 | 1% | 23% |
| deepseek67b | bug fixing | 1022 | 0% | 0% |
| llama8b | output prediction | 2163 | 7% | 7% |
| llama8b | bug fixing | 907 | 0% | 2% |
| qwen7b | output prediction | 1971 | 5% | 4% |
| qwen7b | bug fixing | 944 | 2% | 1% |
