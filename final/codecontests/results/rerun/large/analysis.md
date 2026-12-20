# FIXI analysis: run `data_large` (72 test programs)

## 1. Rewriting quality

| Method | passed V | mean LM-CC | Δ LM-CC vs original (mean / median) | LM-CC lower than original | lines (mean) |
|---|---|---|---|---|---|
| M0 original | 0% | 39.57 | +0.00 / +0.00 | 0% | 30.7 |
| M1 readability prompt | 19% | 39.69 | +0.12 / +0.00 | 11% | 30.4 |
| M2 LM-CC prompt | 22% | 39.35 | -0.22 / +0.00 | 14% | 30.7 |
| base 1.5B, FIXI prompt | 21% | 39.80 | +0.23 / +0.00 | 11% | 31.0 |
| M3 FIXI (SFT) | 42% | 38.56 | -1.01 / +0.00 | 28% | 29.8 |
| M4 FIXI (SFT+DPO) | 10% | 38.97 | -0.60 / +0.00 | 10% | 29.8 |
| best-of-4 low LM-CC | 100% | 35.03 | -4.54 / -2.60 | 68% | 28.2 |
| best-of-4 high LM-CC | 89% | 47.25 | +7.68 / +7.40 | 8% | 36.8 |

Why FIXI rewrites were rejected by V (test set): {'ok': 30, 'tests': 41, 'unchanged': 1}

Why FIXI+DPO rewrites were rejected by V (test set): {'tests': 62, 'ok': 7, 'parse': 2, 'slow': 1}

## 2. Reader accuracy and odds ratios vs the original (GEE logistic, clustered by program)


### output prediction

| Method | acc deepseek67b | acc llama8b | acc qwen7b | OR pooled [95% CI] | p |
|---|---|---|---|---|---|
| M0 original | 0.088 | 0.131 | 0.177 | reference | |
| M1 readability prompt | 0.094 | 0.123 | 0.191 | 1.03 [0.95, 1.13] | 0.440 |
| M2 LM-CC prompt | 0.094 | 0.125 | 0.177 | 1.00 [0.90, 1.11] | 1.000 |
| base 1.5B, FIXI prompt | 0.094 | 0.123 | 0.194 | 1.04 [0.94, 1.15] | 0.421 |
| M3 FIXI (SFT) | 0.094 | 0.131 | 0.197 | 1.08 [0.95, 1.22] | 0.252 |
| M4 FIXI (SFT+DPO) | 0.085 | 0.134 | 0.177 | 1.00 [0.97, 1.03] | 1.000 |
| best-of-4 low LM-CC | 0.077 | 0.111 | 0.231 | 1.07 [0.92, 1.24] | 0.380 |
| best-of-4 high LM-CC | 0.066 | 0.117 | 0.194 | 0.94 [0.79, 1.12] | 0.502 |

Low vs high LM-CC variant (same generator, both valid): OR 1.14 [0.94, 1.38], p = 0.185

### bug fixing

| Method | acc deepseek67b | acc llama8b | acc qwen7b | OR pooled [95% CI] | p |
|---|---|---|---|---|---|
| M0 original | 0.151 | 0.233 | 0.203 | reference | |
| M1 readability prompt | 0.135 | 0.234 | 0.193 | 0.94 [0.83, 1.07] | 0.344 |
| M2 LM-CC prompt | 0.169 | 0.227 | 0.203 | 1.02 [0.88, 1.19] | 0.746 |
| base 1.5B, FIXI prompt | 0.129 | 0.216 | 0.199 | 0.90 [0.78, 1.05] | 0.174 |
| M3 FIXI (SFT) | 0.154 | 0.213 | 0.195 | 0.93 [0.77, 1.13] | 0.490 |
| M4 FIXI (SFT+DPO) | 0.153 | 0.253 | 0.206 | 1.04 [0.97, 1.11] | 0.252 |
| best-of-4 low LM-CC | 0.185 | 0.237 | 0.208 | 1.09 [0.82, 1.44] | 0.575 |
| best-of-4 high LM-CC | 0.149 | 0.251 | 0.171 | 0.95 [0.67, 1.35] | 0.783 |

Low vs high LM-CC variant (same generator, both valid): OR 1.14 [0.81, 1.60], p = 0.459

## 2b. Only programs the method actually rewrote (the gate kept the rewrite)

When a rewrite fails V the original is used, which pulls every method's effect toward zero. Here each method is compared with the original only on the programs it changed (paired by program, accuracy averaged over readers).

| Method | task | programs changed | accuracy original | accuracy rewrite | difference | Wilcoxon p |
|---|---|---|---|---|---|---|
| M1 readability prompt | output prediction | 14 | 0.143 | 0.162 | +0.019 | 0.553 |
| M2 LM-CC prompt | output prediction | 16 | 0.117 | 0.121 | +0.004 | 1.000 |
| base 1.5B, FIXI prompt | output prediction | 15 | 0.084 | 0.107 | +0.022 | 0.344 |
| M3 FIXI (SFT) | output prediction | 30 | 0.131 | 0.151 | +0.020 | 0.307 |
| M4 FIXI (SFT+DPO) | output prediction | 7 | 0.238 | 0.238 | +0.000 | 1.000 |
| best-of-4 low LM-CC | output prediction | 72 | 0.129 | 0.136 | +0.007 | 0.463 |
| best-of-4 high LM-CC | output prediction | 64 | 0.136 | 0.129 | -0.007 | 0.873 |
| M1 readability prompt | bug fixing | 10 | 0.222 | 0.189 | -0.033 | 0.656 |
| M2 LM-CC prompt | bug fixing | 14 | 0.230 | 0.230 | +0.000 | 0.964 |
| base 1.5B, FIXI prompt | bug fixing | 11 | 0.263 | 0.121 | -0.141 | 0.219 |
| M3 FIXI (SFT) | bug fixing | 25 | 0.251 | 0.202 | -0.049 | 0.322 |
| best-of-4 low LM-CC | bug fixing | 61 | 0.201 | 0.214 | +0.013 | 0.854 |
| best-of-4 high LM-CC | bug fixing | 54 | 0.205 | 0.184 | -0.021 | 0.552 |

## 3. Does a bigger LM-CC drop go with a bigger accuracy gain?

Each point is one rewritten version (passed V) of one program; x = LM-CC(version) − LM-CC(original), y = accuracy(version) − accuracy(original), averaged over readers. Negative rho = lower LM-CC goes with higher accuracy.

- output prediction: Spearman rho = -0.014 (p = 0.834, n = 218 versions)
- bug fixing: Spearman rho = -0.172 (p = 0.021, n = 179 versions)

## 3b. LM-CC and accuracy: between programs vs within a program

Between: one point per program (original version): is a program with higher LM-CC harder? Within: all versions of all programs, after subtracting each program's own mean LM-CC and mean accuracy (a fixed-effects view): does changing a program's LM-CC change its accuracy?

| Task | between programs rho (p, n) | within programs rho (p, n) |
|---|---|---|
| output prediction | -0.295 (p = 0.012, n = 72) | -0.034 (p = 0.42, n = 568) |
| bug fixing | -0.205 (p = 0.11, n = 61) | -0.179 (p = 7.9e-05, n = 481) |

## 4. Where does FIXI help? (FIXI − original accuracy, mean over readers, by thirds)

| Split by | third | programs | output prediction | bug fixing |
|---|---|---|---|---|
| original LM-CC | low | 24 | +0.009 | +0.002 |
| original LM-CC | mid | 24 | +0.011 | -0.021 |
| original LM-CC | high | 24 | +0.006 | +0.000 |
| original length (lines) | low | 24 | +0.000 | -0.006 |
| original length (lines) | mid | 25 | +0.003 | +0.005 |
| original length (lines) | high | 23 | +0.023 | -0.024 |
| difficulty (CodeContests) | low | 27 | +0.000 | -0.022 |
| difficulty (CodeContests) | mid | 28 | +0.023 | -0.011 |
| difficulty (CodeContests) | high | 17 | +0.000 | +0.016 |

## 5. Rewrite styles of the 14B generator (all generated variants)

| Style | passed V | Δ LM-CC vs original (median, valid only) | LM-CC lower than original | best variant of its program |
|---|---|---|---|---|
| names | 85% | +0.00 | 26% | 564 of 1553 |
| control | 71% | -2.20 | 69% | 732 of 1553 |
| helper | 76% | +11.50 | 6% | 35 of 1553 |
| combined | 71% | +3.20 | 32% | 222 of 1553 |

## 6. Examples: largest LM-CC drops by FIXI (both versions pass all tests)

### test/1581_A: LM-CC 51.0 → 21.2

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

MOD = 10**9 + 7


def read_int():
    return int(sys.stdin.readline())


def calculate_permutations(n):
    factorial = [1] * (3 * 10**5 + 2)
    for i in range(2, 3 * 10**5 + 1):
        factorial[i] = i * factorial[i - 1] % MOD
    return (n * factorial[2 * n - 1]) % MOD


def main():
    t = read_int()
    while t:
        t -= 1
        n = read_int()
        result = calculate_permutations(n)
        print(result)


main()
```
### test/1594_A: LM-CC 24.6 → 15.6

Original:
```python
import os
from io import BytesIO, IOBase
import sys
import math


def split(word):
    return [char for char in word]


def ncr(n, r, p):
    num = den = 1
    for i in range(r):
        num = (num * (n - i)) % p
        den = (den * (i + 1)) % p
    return (num * pow(den, p - 2, p)) % p


def main():
    for i in range(int(input())):
        n = int(input())
        print(-1 * n + 1, n)


BUFSIZE = 8192


class FastIO(IOBase):
    newlines = 0

    def __init__(self, file):
        self._fd = file.fileno()
        self.buffer = BytesIO()
        self.writable = "x" in file.mode or "r" not in file.mode
        self.write = self.buffer.write if self.writable else None

    def read(self):
        while True:
            b = os.read(self._fd, max(os.fstat(self._fd).st_size, BUFSIZE))
            if not b:
                break
            ptr = self.buffer.tell()
            self.buffer.seek(0, 2), self.buffer.write(b), self.buffer.seek(ptr)
        self.newlines = 0
        return self.buffer.read()

    def readline(self):
        while self.newlines == 0:
            b = os.read(self._fd, max(os.fstat(self._fd).st_size, BUFSIZE))
            self.newlines = b.count(b"\n") + (not b)
            ptr = self.buffer.tell()
            self.buffer.seek(0, 2), self.buffer.write(b), self.buffer.seek(ptr)
        self.newlines -= 1
        return self.buffer.readline()

    def flush(self):
        if self.writable:
            os.write(self._fd, self.buffer.getvalue())
            self.buffer.truncate(0), self.buffer.seek(0)


class IOWrapper(IOBase):
    def __init__(self, file):
        self.buffer = FastIO(file)
        self.flush = self.buffer.flush
        self.writable = self.buffer.writable
        self.write = lambda s: self.buffer.write(s.encode("ascii"))
        self.read = lambda: self.buffer.read().decode("ascii")
        self.readline = lambda: self.buffer.readline().decode("ascii")


sys.stdin, sys.stdout = IOWrapper(sys.stdin), IOWrapper(sys.stdout)
input = lambda: sys.stdin.readline().rstrip("\r\n")
if __name__ == "__main__":
    main()
```
FIXI:
```python
import sys


def calculate_l_r(n):
    l = -1 * n + 1
    r = n
    return l, r


def main():
    for _ in range(int(input())):
        n = int(input())
        l, r = calculate_l_r(n)
        print(l, r)


if __name__ == "__main__":
    main()
```

## 7. Reader error analysis (wrong answers)

| Reader | task | wrong | cut off at the token limit | no final code block |
|---|---|---|---|---|
| deepseek67b | output prediction | 2565 | 2% | 24% |
| deepseek67b | bug fixing | 1163 | 0% | 0% |
| llama8b | output prediction | 2459 | 6% | 6% |
| llama8b | bug fixing | 1053 | 0% | 2% |
| qwen7b | output prediction | 2269 | 5% | 4% |
| qwen7b | bug fixing | 1102 | 2% | 1% |
