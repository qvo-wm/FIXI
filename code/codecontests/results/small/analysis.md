# FIXI analysis: run `data` (60 test programs)

## 1. Rewriting quality

| Method | passed V | mean LM-CC | Δ LM-CC vs original (mean / median) | LM-CC lower than original | lines (mean) |
|---|---|---|---|---|---|
| M0 original | 0% | 39.28 | +0.00 / +0.00 | 0% | 30.9 |
| M1 readability prompt | 18% | 39.45 | +0.17 / +0.00 | 10% | 30.4 |
| M2 LM-CC prompt | 25% | 39.07 | -0.20 / +0.00 | 15% | 30.9 |
| base 1.5B, FIXI prompt | 23% | 39.54 | +0.26 / +0.00 | 12% | 31.2 |
| M3 FIXI (SFT) | 48% | 38.18 | -1.10 / +0.00 | 28% | 30.4 |
| best-of-4 low LM-CC | 100% | 33.75 | -5.53 / -3.10 | 77% | 27.4 |
| best-of-4 high LM-CC | 95% | 48.06 | +8.78 / +8.40 | 7% | 37.8 |

Why FIXI rewrites were rejected by V (test set): {'tests': 24, 'ok': 29, 'unchanged': 6, 'slow': 1}

## 2. Reader accuracy and odds ratios vs the original (GEE logistic, clustered by program)


### output prediction

| Method | acc deepseek67b | acc llama8b | acc qwen7b | OR pooled [95% CI] | p |
|---|---|---|---|---|---|
| M0 original | 0.065 | 0.131 | 0.206 | reference | |
| M1 readability prompt | 0.076 | 0.117 | 0.196 | 0.96 [0.83, 1.10] | 0.557 |
| M2 LM-CC prompt | 0.079 | 0.117 | 0.192 | 0.96 [0.84, 1.10] | 0.547 |
| base 1.5B, FIXI prompt | 0.072 | 0.107 | 0.182 | 0.88 [0.76, 1.01] | 0.066 |
| M3 FIXI (SFT) | 0.082 | 0.120 | 0.223 | 1.07 [0.88, 1.31] | 0.485 |
| best-of-4 low LM-CC | 0.069 | 0.117 | 0.254 | 1.12 [0.92, 1.35] | 0.265 |
| best-of-4 high LM-CC | 0.065 | 0.127 | 0.196 | 0.96 [0.76, 1.20] | 0.719 |

Low vs high LM-CC variant (same generator, both valid): OR 1.16 [0.91, 1.48], p = 0.220

### bug fixing

| Method | acc deepseek67b | acc llama8b | acc qwen7b | OR pooled [95% CI] | p |
|---|---|---|---|---|---|
| M0 original | 0.151 | 0.252 | 0.223 | reference | |
| M1 readability prompt | 0.159 | 0.232 | 0.217 | 0.96 [0.84, 1.10] | 0.553 |
| M2 LM-CC prompt | 0.151 | 0.216 | 0.237 | 0.96 [0.79, 1.16] | 0.655 |
| base 1.5B, FIXI prompt | 0.132 | 0.235 | 0.206 | 0.89 [0.75, 1.05] | 0.153 |
| M3 FIXI (SFT) | 0.146 | 0.226 | 0.190 | 0.86 [0.68, 1.10] | 0.232 |
| best-of-4 low LM-CC | 0.181 | 0.268 | 0.225 | 1.09 [0.79, 1.50] | 0.594 |
| best-of-4 high LM-CC | 0.155 | 0.204 | 0.211 | 0.88 [0.61, 1.26] | 0.478 |

Low vs high LM-CC variant (same generator, both valid): OR 1.24 [0.85, 1.81], p = 0.259

## 2b. Only programs the method actually rewrote (the gate kept the rewrite)

When a rewrite fails V the original is used, which pulls every method's effect toward zero. Here each method is compared with the original only on the programs it changed (paired by program, accuracy averaged over readers).

| Method | task | programs changed | accuracy original | accuracy rewrite | difference | Wilcoxon p |
|---|---|---|---|---|---|---|
| M1 readability prompt | output prediction | 11 | 0.188 | 0.158 | -0.030 | 0.406 |
| M2 LM-CC prompt | output prediction | 15 | 0.147 | 0.124 | -0.022 | 0.438 |
| base 1.5B, FIXI prompt | output prediction | 14 | 0.119 | 0.095 | -0.024 | 0.445 |
| M3 FIXI (SFT) | output prediction | 29 | 0.131 | 0.152 | +0.021 | 0.488 |
| best-of-4 low LM-CC | output prediction | 60 | 0.130 | 0.142 | +0.012 | 0.193 |
| best-of-4 high LM-CC | output prediction | 57 | 0.137 | 0.131 | -0.006 | 0.617 |
| M1 readability prompt | bug fixing | 7 | 0.127 | 0.167 | +0.040 | 0.656 |
| M2 LM-CC prompt | bug fixing | 13 | 0.256 | 0.214 | -0.043 | 0.399 |
| base 1.5B, FIXI prompt | bug fixing | 10 | 0.189 | 0.067 | -0.122 | 0.188 |
| M3 FIXI (SFT) | bug fixing | 23 | 0.290 | 0.237 | -0.053 | 0.164 |
| best-of-4 low LM-CC | bug fixing | 49 | 0.218 | 0.237 | +0.019 | 0.895 |
| best-of-4 high LM-CC | bug fixing | 47 | 0.217 | 0.191 | -0.026 | 0.254 |

## 3. Does a bigger LM-CC drop go with a bigger accuracy gain?

Each point is one rewritten version (passed V) of one program; x = LM-CC(version) − LM-CC(original), y = accuracy(version) − accuracy(original), averaged over readers. Negative rho = lower LM-CC goes with higher accuracy.

- output prediction: Spearman rho = -0.038 (p = 0.605, n = 186 versions)
- bug fixing: Spearman rho = -0.090 (p = 0.276, n = 149 versions)

## 3b. LM-CC and accuracy: between programs vs within a program

Between: one point per program (original version): is a program with higher LM-CC harder? Within: all versions of all programs, after subtracting each program's own mean LM-CC and mean accuracy (a fixed-effects view): does changing a program's LM-CC change its accuracy?

| Task | between programs rho (p, n) | within programs rho (p, n) |
|---|---|---|
| output prediction | -0.253 (p = 0.052, n = 60) | -0.011 (p = 0.83, n = 420) |
| bug fixing | -0.066 (p = 0.65, n = 49) | -0.127 (p = 0.019, n = 343) |

## 4. Where does FIXI help? (FIXI − original accuracy, mean over readers, by thirds)

| Split by | third | programs | output prediction | bug fixing |
|---|---|---|---|---|
| original LM-CC | low | 20 | -0.007 | -0.086 |
| original LM-CC | mid | 20 | +0.020 | -0.019 |
| original LM-CC | high | 20 | +0.010 | +0.020 |
| original length (lines) | low | 22 | +0.013 | -0.063 |
| original length (lines) | mid | 19 | +0.022 | -0.026 |
| original length (lines) | high | 19 | -0.011 | +0.022 |
| difficulty (CodeContests) | low | 22 | -0.022 | -0.014 |
| difficulty (CodeContests) | mid | 18 | +0.016 | +0.000 |
| difficulty (CodeContests) | high | 20 | +0.033 | -0.047 |

## 5. Rewrite styles of the 14B generator (all generated variants)

| Style | passed V | Δ LM-CC vs original (median, valid only) | LM-CC lower than original | best variant of its program |
|---|---|---|---|---|
| names | 84% | +0.00 | 24% | 160 of 451 |
| control | 71% | -2.00 | 69% | 207 of 451 |
| helper | 76% | +12.00 | 7% | 15 of 451 |
| combined | 72% | +4.20 | 33% | 69 of 451 |

## 6. Examples: largest LM-CC drops by FIXI (both versions pass all tests)

### test/1620_A: LM-CC 21.0 → 8.8

Original:
```python
t = int(input())
for _ in range(t):
    s = input()
    ini = 1
    n = len(s)
    a = [0 for i in range(n)]
    a[1] = 1
    kk = 0
    for i in s:
        if i == "N":
            kk += 1
    if kk == 1:
        print("NO")
    else:
        print("YES")
```
FIXI:
```python
t = int(input())
for _ in range(t):
    s = input()
    if s.count("N") != 1:
        print("YES")
        continue
    print("NO")
```
### test/1618_F: LM-CC 35.4 → 25.8

Original:
```python
a, b = map(int, input().split())
x = bin(a)[2:]
y = bin(b)[2:]


def add0(s):
    while s[-1] == "0":
        s = s[0 : len(s) - 1]
    return s[::-1]


def add1(s):
    s += "1"
    return s[::-1]


v = []
check = []
v.append(x)
check.append(x)
ans = False
while len(v) > 0:
    t = v[0]
    del v[0]
    if t == y:
        ans = True
        break
    else:
        q = add0(t)
        if len(q) < 65 and q not in check:
            v.append(q)
            check.append(q)
        q = add1(t)
        if len(q) < 65 and q not in check:
            v.append(q)
            check.append(q)
if ans:
    print("YES")
else:
    print("NO")
```
FIXI:
```python
a, b = map(int, input().split())
x = bin(a)[2:]
y = bin(b)[2:]


def add0(s):
    while s[-1] == "0":
        s = s[:-1]
    return s[::-1]


def add1(s):
    s += "1"
    return s[::-1]


v = [x]
check = [x]
while v:
    t = v.pop(0)
    if t == y:
        print("YES")
        exit()
    q = add0(t)
    if len(q) < 65 and q not in check:
        v.append(q)
        check.append(q)
    q = add1(t)
    if len(q) < 65 and q not in check:
        v.append(q)
        check.append(q)
print("NO")
```

## 7. Reader error analysis (wrong answers)

| Reader | task | wrong | cut off at the token limit | no final code block |
|---|---|---|---|---|
| deepseek67b | output prediction | 1889 | 3% | 26% |
| deepseek67b | bug fixing | 820 | 0% | 0% |
