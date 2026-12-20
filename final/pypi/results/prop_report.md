# FIXI: reproduction of the proposal (December 2026)

## What was done
The proposal's method was run end to end:
1. **Candidate rewrites:** for each training codebase, rewrites aimed at names, control flow, decomposition, and all three combined.
2. **Checks:** behaviour on recorded and hidden inputs, the public interface, and kept docs and type hints.
3. **Scoring:** LM-CC for every valid version.
4. **SFT** on lower-scoring valid rewrites, then **DPO** on pairs whose scores differ by more than 5%.
5. **Comparison on held-out code:** the original, a readability prompt, an LM-CC prompt, SFT, and SFT+DPO.
6. **Usefulness:** feature addition, bug fixing and output prediction, with a Qwen solver and a second solver from another family.

## Changes from the proposal
| Proposal | Here | Why |
|---|---|---|
| CodeContests / LiveCodeBench programs | 244 small PyPI packages (100-400 lines) with recorded behaviour probes; fixed split 144 train / 40 validation / 60 test | Real multi-file code with recorded behaviour and 506 existing feature tasks |
| Llama scorer (LM-CC) | LM-CC as released by its authors (CodeLlama-7B), on code with comments and docstrings removed | Deleting docs alone lowered raw LM-CC about 35%; rewrites must keep docs and type hints |
| Proposal's rewrite prompts | Proposal prompts plus prompts that aim directly at a lower LM-CC | With the proposal prompts only 6 of 61 valid rewrites scored lower |
| Rewriting model not specified | Qwen3-Coder-30B-A3B (local, 16 tries per prompt set) and ChatGPT (GPT 6.2 sol, one rewrite per codebase, via a self-checking kit) | |
| Second solver family | IBM Granite 3.3 8B Instruct (Apache 2.0) | |
| (addition) | One extra model trained on "any valid version -> lowest-scoring version" pairs (sft_ext) | Reported separately; not part of the proposal |

The validation codebases were not used: all training settings were fixed in advance.

## Training data (144 training codebases)
- SFT, as proposed: 532 examples from 132 codebases. Typical score drop: 2.9%.
- SFT, extended: 1,024 examples from 140 codebases. Typical drop: 10.2%.
- DPO: 1,326 pairs from 140 codebases. Typical gap: 16.9%.
- Model: Qwen2.5-Coder-1.5B-Instruct with QLoRA (4-bit, rank 16). SFT: 2 epochs at learning rate 2e-4. DPO: 1 epoch, beta 0.1, starting from the SFT model, with the SFT model as reference.

## RQ1: does the trained rewriter lower LM-CC on unseen code?
Each method makes one greedy rewrite per test codebase. "Valid" means the rewrite passed every check; an invalid rewrite counts as the original (0% change).
```
RQ1: code-only LM-CC vs the original, 60 test codebases (invalid rewrite = original, 0% change)
method        valid  lower >5% lower  mean change [95% CI]     median
readable      13/60      1         0    +0.0% [-0.2, +0.2]   +0.0%
lmcc_prompt    8/60      1         0    +0.0% [-0.1, +0.2]   +0.0%
sft           17/60      8         3    -0.5% [-1.2, -0.1]   +0.0%
sft_dpo        5/60      5         4    -0.9% [-1.9, -0.1]   +0.0%
sft_ext       14/60     10         4    -0.7% [-1.5, +0.1]   +0.0%
  readable     why invalid: {'no change': 30, 'public interface': 10, 'recorded behaviour': 6, 'cut off': 1}
  lmcc_prompt  why invalid: {'dropped docs or hints': 14, 'public interface': 20, 'recorded behaviour': 6, 'no change': 11, 'cut off': 1}
  sft          why invalid: {'no change': 36, 'recorded behaviour': 5, 'fresh inputs': 1, 'dropped docs or hints': 1}
  sft_dpo      why invalid: {'no usable code': 9, 'recorded behaviour': 34, 'dropped docs or hints': 4, 'fresh inputs': 1, 'public interface': 6, 'no change': 1}
  sft_ext      why invalid: {'recorded behaviour': 32, 'public interface': 4, 'dropped docs or hints': 6, 'no usable code': 2, 'cut off': 1, 'fresh inputs': 1}
```

## RQ2: do the rewrites help a solver from the same family (Qwen2.5-Coder-7B)?
4 samples per task at temperature 0.7, whole-file replies. Each method is compared with the original only on codebases where its rewrite was valid.
```
qwen7b: pass rate on each version, change vs the original in points [95% CI over codebases]
  feature  original  36.2%  (60 codebases)
           readable      -1.3 [-5.5, +2.9]  (13 codebases)
           lmcc_prompt   -0.6 [-7.4, +6.4]  (8 codebases)
           sft           -1.2 [-6.2, +5.5]  (17 codebases)
           sft_dpo       -2.2 [-6.0, +2.0]  (5 codebases)
           sft_ext       +4.1 [+0.0, +8.7]  (14 codebases)
  predict  original  65.7%  (60 codebases)
           readable      +0.5 [-3.4, +4.1]  (13 codebases)
           lmcc_prompt   +0.8 [-2.3, +4.3]  (8 codebases)
           sft           -0.9 [-3.5, +1.7]  (17 codebases)
           sft_dpo       +0.6 [+0.0, +1.9]  (5 codebases)
           sft_ext       +0.2 [-1.8, +1.8]  (14 codebases)
  bugfix   original  30.4%  (60 codebases)
           readable      +1.9 [-9.6, +13.5]  (13 codebases)
           lmcc_prompt  +12.5 [-4.2, +29.2]  (8 codebases)
           sft           -4.9 [-11.8, +1.5]  (17 codebases)
           sft_dpo      +16.7 [+0.0, +40.0]  (5 codebases)
           sft_ext       +3.6 [-7.7, +14.3]  (14 codebases)
```

## RQ3: does it carry over to another model family (Granite 3.3 8B)?
```
granite8b: pass rate on each version, change vs the original in points [95% CI over codebases]
  feature  original  22.7%  (60 codebases)
           readable      +0.4 [-3.3, +3.5]  (13 codebases)
           lmcc_prompt   -0.8 [-5.6, +4.1]  (8 codebases)
           sft           -1.4 [-4.8, +1.8]  (17 codebases)
           sft_dpo       -1.9 [-12.2, +8.3]  (5 codebases)
           sft_ext       +1.7 [-1.8, +5.0]  (14 codebases)
  predict  original  59.5%  (60 codebases)
           readable      -1.0 [-3.6, +1.2]  (13 codebases)
           lmcc_prompt   +2.0 [+0.0, +3.5]  (8 codebases)
           sft           -1.5 [-5.5, +2.6]  (17 codebases)
           sft_dpo       -5.6 [-10.0, -1.2]  (5 codebases)
           sft_ext       +0.9 [-2.9, +4.7]  (14 codebases)
  bugfix   original  13.7%  (60 codebases)
           readable      -5.1 [-13.5, +1.9]  (13 codebases)
           lmcc_prompt   -2.1 [-10.4, +7.3]  (8 codebases)
           sft           +0.5 [-8.3, +8.8]  (17 codebases)
           sft_dpo       -6.7 [-20.0, +3.3]  (5 codebases)
           sft_ext       -1.8 [-8.3, +4.2]  (14 codebases)
```

## Findings
1. **The trained rewriters lowered LM-CC only slightly on unseen code:** SFT -0.5% on average, SFT+DPO -0.9%, extended SFT -0.7%. The prompted base model did not lower it at all.
2. **The main obstacle was keeping behaviour unchanged.** SFT mostly learned to copy its input (36 of 60 replies unchanged). DPO lowered the score more when it succeeded (up to -24%), but broke recorded behaviour in 34 of 60 codebases.
3. **No clear usefulness effect for either solver.** Most differences are within a few points, with ranges that include zero. Bug-fixing results are especially noisy, because each version gets its own planted bugs and some methods have only 5-17 valid codebases.
4. **The training signal was weak.** With the proposal's kinds of edits, a lower LM-CC was rare (6 of 61 valid rewrites in the first trial). Even counting every valid version, typical gains were about 3%.

## Limitations
- "Valid" means a rewrite passed our checks. One known rewrite passed them and still changed behaviour; it was removed from training.
- The comparisons rest on few valid rewrites (5-17 per method out of 60 codebases).
- Bug-fixing tasks are planted per version, so versions are not compared on identical bugs.
- The data is a single run with one seed; the 5% gap is taken as the noise threshold because LM-CC is deterministic.

## Files
- **Code:** `prop/` (data.py, train.py, infer.py, judge_gen.py, tasks.py, useful.py, report.py); `scripts/prop_rest.sh`, `prop_train.sh`, `prop_eval.sh`
- **Results:** `data/raw/prop/eval/`, `data/raw/prop/useful/`; `results/prop_rq1.txt`, `prop_rq2_qwen7b.txt`, `prop_rq3_granite8b.txt`
- **Lab machines:** adapters in `/scratch/qvo/fixi/models/` on isc2357-06 (`sft_ext` on isc2358-13), with copies in `~/fixi_xfer/`
