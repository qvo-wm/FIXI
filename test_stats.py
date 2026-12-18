import numpy as np, pytest
from fixi_lib.stats import *
def sim(sd, seed, ncb=30, nt=8, N=8, vs=("orig", "a", "b", "c", "d", "e")):
    r = np.random.default_rng(seed); R = []
    for c in range(ncb):
        e = {v: r.normal(0, sd) if v != "orig" else 0 for v in vs}; tl = r.normal(0, 1.2, nt)
        for v in vs:
            for t in range(nt): p = 1 / (1 + np.exp(-(tl[t] + e[v]))); R.append(dict(cb=str(c), variant=v, tid=str(t), res=["pass" if x else "tests" for x in r.random(N) < p]))
    return R
def test_null_is_not_flagged():
    g = [np.mean(split_gain(cube(sim(0, s)), 30)) for s in range(12)]; assert abs(np.mean(g)) < .012
def test_noise_test_false_positive_rate():
    # nominal 5%; 80 datasets, so more than 10 hits has probability below 0.5% if calibrated
    assert sum(between_var(cube(R := sim(0, s)), R, 60)[2] < .05 for s in range(7000, 7080)) <= 10
def test_planted_effect_is_found():
    R = sim(1.0, 1); C = cube(R); assert np.mean(split_gain(C, 50)) > .08 and between_var(C, R, 60)[2] < .05
def test_paired(): 
    R = [dict(cb="1", variant=v, tid=t, res=["pass"] * k + ["tests"] * (4 - k)) for v, k in (("orig", 1), ("a", 3)) for t in "xy"]; assert paired(cube(R), "a") == [.5]
