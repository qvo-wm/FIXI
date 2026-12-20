"""Text of the project report, written once and rendered to Word (build_docx.js) and LaTeX (build_tex.py).
Inline markup: **bold**, *italic*, `code`, $math$ (\\theta, \\beta, subscripts), [@key] or [@key1,key2] for a parenthetical citation.
Every number comes from results/ (prop_rq1.txt, prop_rq2_qwen7b.txt, prop_rq3_granite8b.txt, prop_trial2_report.txt,
prop_trial_gpt_report.txt, step4_report.txt, pilot_report.txt, classifier_report.txt) or from the run logs."""

TITLE = "FIXI: Learning to Reduce LLM-Oriented Code Difficulty"
SUBTITLE = "Project Report"
HEADER = "Deep Learning Project Report – Fall 2026"
AUTHORS = "Md Nahid Siddique & Quan Vo"
AFFIL = "Department of Computer Science, William & Mary"

ABSTRACT = (
    "FIXI proposed to train a small model that rewrites code so that an LLM-oriented difficulty score, LM-CC, goes down while "
    "behaviour is preserved, and then to test whether the rewritten code helps other LLMs with later tasks. We implemented the "
    "proposed method end to end on 244 small Python packages from PyPI: candidate rewrites from Qwen3-Coder-30B and ChatGPT, "
    "behaviour checks, code-only LM-CC scoring, supervised fine-tuning (SFT) and direct preference optimization (DPO) of "
    "Qwen2.5-Coder-1.5B with QLoRA, and an evaluation on 60 held-out packages with two frozen solver models. The result is "
    "negative. Rewrites of the kinds the proposal names (better names, simpler control flow, decomposition) usually raised LM-CC, "
    "so lower-scoring examples were scarce. On held-out code the trained rewriters lowered code-only LM-CC by 0.5–0.9% on "
    "average: SFT mostly copied its input (36 of 60 replies unchanged), and DPO lowered the score further when it succeeded but "
    "changed recorded behaviour in 34 of 60 packages. Neither Qwen2.5-Coder-7B nor Granite 3.3 8B did clearly better on the "
    "rewritten code in feature addition, output prediction or bug fixing. We release the pipeline so that it can be rerun on "
    "other data by editing one configuration section."
)

# Each section: (heading, [blocks]); block = ("p", text) | ("sub", text) | ("bullets", [text]) | ("eq", latex, plain)
# | ("table", key) | ("numbered", [text]) | ("code", text)
SECTIONS = [
 ("Introduction", [
  ("p", "LLMs are increasingly used to read and modify software, yet human-oriented maintainability metrics may not reflect what "
        "makes code hard for a model. Recent studies report accuracy losses from added code complexity [@chen2026b] and from "
        "behaviour-preserving transformations [@mahmud2026]. LM-CC [@xie2026] is a difficulty score designed for LLMs: it measures "
        "complexity through an entropy-guided semantic hierarchy built with a code model."),
  ("p", "FIXI proposed a trainable rewriter that lowers LM-CC while preserving checked behaviour, and asked three questions. "
        "**RQ1:** can a trained model reduce difficulty while preserving tested behaviour? **RQ2:** do these reductions improve "
        "independent reasoning and editing? **RQ3:** do the benefits transfer to an LLM from another family?"),
  ("p", "This report describes a faithful reproduction of the proposed method with a small number of documented changes "
        "(Section 4), its results, and what they mean. Our contributions are:"),
  ("bullets", [
   "an end-to-end implementation of the proposal: candidate generation, behaviour checks, LM-CC scoring, SFT and DPO training, "
   "and a five-way comparison on held-out code with two solver models;",
   "a negative result with an analysis of why it occurs: the proposal's kinds of edits rarely lower LM-CC, and a 1.5B model "
   "either copies the code or breaks it;",
   "a reusable pipeline that runs every step from one configuration file, so the study can be repeated on other code."]),
 ]),
 ("Related Work", [
  ("p", "**LLM-oriented code difficulty.** LM-CC measures complexity through an entropy-guided semantic hierarchy and studies "
        "prompted score reductions [@xie2026]. Identifier removal and behaviour-preserving mutations impair code reasoning "
        "[@le2025,orvalho2025]. Cleaner repositories can reduce token use without improving pass rates [@trivedi2026], while "
        "perturbations can reduce agent success [@mahmud2026]."),
  ("p", "**Memorization in code evaluation.** Benchmark success can reflect memorized repository cues [@chen2026a]. "
        "LiveCodeBench supports evaluation on dated problems [@jain2025]."),
  ("p", "**Learned code rewriting.** Prompted readability refactoring can be unstable [@peitek2026,horikawa2026]. Trained "
        "rewriters target speed [@shypula2024] or extract-method refactoring [@palit2024]. Findings on over-editing and limited SFT "
        "generalization motivate preference training [@zhu2026]. FIXI instead targets an LLM-oriented difficulty metric and tests "
        "whether reductions improve downstream performance across models."),
 ]),
 ("Method", [
  ("p", "For code $x$, a rewriter $R_\\theta$, the fixed difficulty estimator $D$ (LM-CC) and a preservation checker $V$, the proposal's "
        "objective is"),
  ("eq", r"\min_\theta \; \mathbb{E}_x\left[D(R_\theta(x))\right] \quad \text{subject to} \quad V(x, R_\theta(x)) = 1.",
         "min over θ of E_x[ D(R_θ(x)) ]  subject to  V(x, R_θ(x)) = 1"),
  ("p", "As proposed, the objective is pursued in two stages: SFT on valid rewrites that score lower than the original, then DPO "
        "that prefers lower-scoring valid rewrites over higher-scoring ones. The rewriter sees only the current code."),
  ("sub", "Data"),
  ("p", "We used 244 small codebases collected from pure-Python wheels on PyPI (popularity ranks 2,000–15,000, permissive "
        "licences, near-duplicates removed), each a standalone module or a small package of 100–400 non-blank lines. Every codebase "
        "carries *recorded behaviour*: calls into its public interface (probes) written by Qwen3-Coder-30B-A3B, kept only if they "
        "return the same result on three runs. The split was fixed by codebase before any rewrite or score existed: 144 training, "
        "40 validation and 60 test codebases. The 60 test codebases come with 506 feature-addition tasks from an earlier phase of "
        "the project, each with check calls whose expected results are what at least 60% of five independent solutions agree on."),
  ("sub", "Candidate rewrites"),
  ("p", "Each training codebase received rewrites of the four kinds the proposal names: names, control flow, decomposition, and "
        "all three combined. The rewriting model was Qwen3-Coder-30B-A3B-Instruct (AWQ), 4 tries per kind at temperature 0.8, with "
        "two prompt sets: the proposal's kinds of edit as stated, and the same kinds aimed explicitly at a lower LM-CC (shorter, "
        "flatter, more conventional code, keeping every docstring, comment and type hint). In addition, ChatGPT (GPT 6.2 sol) "
        "rewrote each training codebase once through a self-checking kit: a zip file with the code, instructions and a checker that "
        "ChatGPT ran itself. Test and validation codebases were never sent to ChatGPT."),
  ("sub", "Behaviour checks"),
  ("p", "A rewrite counts as *valid* only if it parses; differs from the original beyond formatting; keeps the public interface "
        "(every public name, parameter name and kind, and number of defaults); gives the same result on every recorded probe; and "
        "gives the same result on *fresh* probes, which the 30B model wrote separately with a request for unusual inputs and which "
        "no rewriting model saw. For rewrites aimed at LM-CC, every public docstring must also stay at least 80% similar and no "
        "public type hint may be dropped. All generated code ran in a sandbox (bubblewrap or Singularity) without network access."),
  ("sub", "Difficulty scoring"),
  ("p", "We used the LM-CC authors' released implementation with CodeLlama-7B in 16-bit precision and default settings, summing "
        "over the files of a codebase. Deleting all comments and docstrings alone lowered raw LM-CC by a median 35% on the trial "
        "codebases, so a rewriter could lower the score simply by removing documentation. We therefore score *code-only* LM-CC: "
        "comments and docstrings are stripped from every version before scoring. Scoring the same code twice gave identical "
        "results, so there is no measurement noise from which to derive the proposal's score-gap threshold; we fixed it at 5% in "
        "advance as the smallest difference worth learning."),
  ("sub", "Training"),
  ("p", "Training examples were built from every valid version of every training codebase. **SFT, as proposed:** the original as "
        "input, each valid version scoring lower than the original as target. **DPO:** the original as input; a lower-scoring "
        "valid version (the original itself is a possible output) is preferred over a higher-scoring one when the two scores differ "
        "by more than 5%; at most 10 pairs per codebase, largest gaps first. We also trained one model beyond the proposal, "
        "**extended SFT:** any valid version as input and the lowest-scoring version of that codebase as target, when the gap "
        "exceeds 5%, at most 10 per codebase."),
  ("p", "The student was Qwen2.5-Coder-1.5B-Instruct [@hui2024] with QLoRA [@dettmers2023]: 4-bit NF4 weights with double "
        "quantization, LoRA rank 16, alpha 32 and dropout 0.05 on all attention and MLP projections, examples up to 12,288 tokens, "
        "gradient accumulation over 8 examples, AdamW with a linear schedule and 5% warm-up. SFT ran 2 epochs at learning rate "
        "2e-4; DPO ran 1 epoch at 2e-5 with $\\beta = 0.1$, starting from the SFT model, which was also the reference model. All settings "
        "were fixed before training; the validation codebases were not used for tuning."),
  ("sub", "Evaluation"),
  ("p", "As proposed, five methods rewrote each of the 60 test codebases once: the base 1.5B model prompted for readability, the "
        "base model prompted for a lower LM-CC, SFT, and SFT followed by DPO, plus the extended SFT model. Rewrites were greedy "
        "(temperature 0, at most 12,000 tokens) and passed through the same checks; an invalid rewrite counts as the unchanged "
        "original. RQ1 compares code-only LM-CC with the original."),
  ("p", "For RQ2 and RQ3, a frozen solver attempted three kinds of task on the original and on every valid rewrite, 4 samples per "
        "task at temperature 0.7, replying with whole files:"),
  ("bullets", [
   "**Feature addition** (506 tasks): passes if the task's checks pass and the recorded behaviour it should keep is unchanged.",
   "**Output prediction** (476 items, at most 8 per codebase, the same items on every version): predict the return value of a "
   "recorded probe; graded against the recorded result.",
   "**Bug fixing** (350 tasks): for each version, up to 3 single-operator mutants (for example `<` turned into `<=`) that change "
   "between 1% and 50% of the recorded probes; the bug report shows one failing call with its expected and actual result; "
   "passes if every recorded probe passes after the fix."]),
  ("p", "The solvers were Qwen2.5-Coder-7B-Instruct (RQ2) and IBM Granite 3.3 8B Instruct (RQ3). For each method we report the "
        "mean per-codebase difference in pass rate from the original, with a 95% bootstrap interval over codebases (5,000 "
        "resamples). Only codebases where the method produced a valid rewrite enter its comparison."),
 ]),
 ("Changes from the Proposal", [
  ("p", "We kept the proposal's structure and changed only what the setting required. Table 1 lists every change."),
  ("table", "changes"),
  ("p", "The proposal's contamination check (CodeContests validation versus dated LiveCodeBench problems) does not apply to our "
        "data and was not run. Normalized edit distance, token counts and GPU time were recorded only in part (Section 5.5)."),
 ]),
 ("Results", [
  ("sub", "Trials before training"),
  ("p", "Before training we ran 20 training codebases through candidate generation, with a bar set in advance: at least 10 of 20 "
        "codebases needed a valid rewrite scoring more than 5% lower. Table 2 summarizes the trials. With the proposal's prompts "
        "and raw LM-CC, 61 of 80 rewrites were valid but only 6 scored lower; typical changes were +18% for names, +13% for control "
        "flow, +7% for decomposition and +8% for the combined rewrite, and only 1 of 20 codebases had a rewrite more than 5% lower. "
        "Better names and more explicit control flow make code longer, and LM-CC grows with length. Prompts aimed at LM-CC and "
        "code-only scoring helped but stayed below the bar (5 of 20). ChatGPT came closest (9 of 20). We completed the "
        "reproduction anyway, pooling all sources, so that every research question could be answered."),
  ("table", "trials"),
  ("sub", "Training data"),
  ("p", "Across all 144 training codebases, 132 had at least one valid version scoring below the original. Table 3 gives the "
        "training sets. ChatGPT's rewrites added 27 codebases with a lower-scoring version (132 against 105 with Qwen alone). The "
        "typical gain in the proposal's SFT examples was small, 2.9%."),
  ("table", "data"),
  ("p", "DPO separated its pairs almost perfectly: by the end of its single epoch, pair accuracy was 0.97–1.00 with a mean "
        "reward margin of +14 to +20, a sign that the policy moved far from the SFT model."),
  ("sub", "RQ1: difficulty reduction"),
  ("p", "Table 4 shows the result on the 60 test codebases. The trained rewriters lowered code-only LM-CC slightly but reliably "
        "(SFT −0.5%, SFT+DPO −0.9%, both with intervals below zero); the prompted base model did not lower it at all. Validity is "
        "the binding constraint. SFT mostly learned to copy: 36 of its 60 replies were unchanged code. DPO rarely copied but "
        "changed recorded behaviour in 34 of 60 codebases; when its rewrites were valid, the drops were large (up to 24%). The "
        "prompted baselines mostly edited comments, which code-only LM-CC ignores, or broke the public interface."),
  ("table", "rq1"),
  ("sub", "RQ2 and RQ3: usefulness for other models"),
  ("p", "Tables 5 and 6 give the change in pass rate on each method's valid rewrites. There is no consistent effect. Most differences are "
        "a few points with intervals that include zero, and the larger ones rest on very few codebases and point in opposite "
        "directions: SFT+DPO raised Qwen's bug fixing by 16.7 points but lowered Granite's output prediction by 5.6, each on 5 "
        "codebases. Extended SFT's +4.1 points on feature addition for Qwen is the closest to an effect, but its interval touches "
        "zero and it is not part of the proposal. Bug-fixing results are the noisiest because each version receives its own "
        "planted bugs."),
  ("table", "useful_qwen"),
  ("table", "useful_granite"),
  ("sub", "Cost"),
  ("p", "Candidate generation and code-only scoring for the 124 remaining training codebases took about 70 minutes on four GPUs "
        "(two prompt sets, 32 candidates per codebase). Extended SFT trained in 51 minutes on one 32 GB GPU and DPO in 42 minutes on one 48 GB GPU. The "
        "usefulness runs generated about 10.7 million tokens with Qwen2.5-Coder-7B and 11.7 million with Granite 3.3 8B across four "
        "GPUs (13–35 minutes per GPU for Qwen, 44–105 minutes for Granite)."),
 ]),
 ("Additional Experiments", [
  ("p", "Before the reproduction we ran three related studies on the same kind of code. They help interpret the main result."),
  ("bullets", [
   "**Rewriting for task success directly.** On 35 codebases (272 tasks, 32,192 attempts by Qwen2.5-Coder-7B), the best rewrite, "
   "chosen on half of the tasks, changed the pass rate on the other half by −0.3 points [−1.6, +1.2]; deliberately tangled code "
   "lost only 1.9 points [−4.0, +0.2]. For small codebases shown whole in the prompt, the form of the code matters little.",
   "**Predicting task difficulty.** A linear probe on the solver's hidden state predicted per-task pass rates on 209 unseen "
   "codebases (1,756 tasks) with rank correlation 0.43 [0.38, 0.49], against 0.14 for LM-CC. The request alone did as well "
   "(0.43); the code alone reached 0.21. Difficulty lies mostly in the task, not the code.",
   "**Larger codebases with an agent.** On 30 packages of 2,000–8,000 lines (116 tasks, 1,856 runs by a Qwen3-Coder-30B agent), "
   "script-made messy versions lowered the pass rate from 63.4% to 57.9%, −5.5 points [−10.8, −0.4]. Code form starts to matter "
   "when the model must explore a codebase it cannot see at once."]),
 ]),
 ("Discussion", [
  ("p", "**Why the method did not work here.** Three things combined. First, the training signal was weak: the edits the "
        "proposal names usually add tokens, and LM-CC grows with length, so lower-scoring rewrites were rare and their gains small. "
        "Second, keeping behaviour while shortening code is hard for a 1.5B model; with small targets, copying the input is a "
        "nearly optimal SFT solution, and DPO, which pushes away from copying, mostly broke the code. Third, on small codebases "
        "that fit in one prompt, our earlier pilot found that even large changes in code form hardly move solver success, so a "
        "small LM-CC reduction had little room to help."),
  ("p", "**What might work.** Rewards from verified behaviour during training (reinforcement learning with the checker in the "
        "loop) rather than filtering afterwards; a larger student; and, given the agent study, larger codebases where models "
        "must navigate. Testing the proposal's own data (CodeContests) would show whether the first finding is specific to "
        "library code."),
  ("sub", "Threats to validity"),
  ("bullets", [
   "\"Valid\" means a rewrite passed our checks, not that it is equivalent. One Qwen rewrite passed every check yet changed "
   "behaviour (an empty-dictionary case in `deep_update`); we found it by reading and removed it from training.",
   "Few valid rewrites (5–17 of 60 per method) limit the power of the usefulness comparisons.",
   "Bug-fixing tasks are planted per version, so versions are not compared on identical bugs.",
   "Probes, fresh inputs and feature tasks were written by a model; their coverage is bounded.",
   "PyPI code may appear in the pretraining data of every model used, and we ran one seed of every stochastic step."]),
 ]),
 ("Reproducibility", [
  ("p", "All code is in the project repository. One command runs every step on a single GPU machine, starting and stopping "
        "model servers and skipping completed steps:"),
  ("code", "python -m pipeline.run CONFIG.toml"),
  ("p", "Only the `[data]` section of the configuration needs to change for new code. `configs/proposal_dec2026.toml` describes the run reported here. Every model is pinned to a "
        "Hugging Face revision, and the Python environment is listed in `configs/requirements.lock`."),
 ]),
 ("Conclusion", [
  ("p", "We reproduced the FIXI proposal end to end on 244 Python packages. Trained with SFT and DPO, a 1.5B rewriter lowered "
        "code-only LM-CC by less than 1% on held-out code, mainly because behaviour-preserving rewrites that lower the score are "
        "rare and hard for a small model to produce. The rewrites did not measurably help a 7B or 8B solver with feature addition, "
        "output prediction or bug fixing. Lowering an LLM-oriented difficulty score is not, in this setting, a practical path to "
        "code that LLMs work with better."),
 ]),
]

TABLES = {
 "changes": dict(caption="Table 1: Changes from the proposal.", widths=[30, 34, 36],
  header=["Proposal", "This work", "Reason"],
  rows=[
   ["CodeContests and LiveCodeBench programs (30–150 lines)", "244 PyPI packages (100–400 lines); 144 / 40 / 60 split", "Real multi-file code with recorded behaviour and 506 existing feature tasks"],
   ["LM-CC on the code as written", "LM-CC on code with comments and docstrings removed", "Deleting docs alone lowered LM-CC by a median 35%"],
   ["Rewrites for names, control flow, decomposition", "The same, plus prompts aimed at a lower LM-CC", "The proposal's edits rarely lowered LM-CC (6 of 61)"],
   ["Rewriting model not specified", "Qwen3-Coder-30B-A3B and ChatGPT (GPT 6.2 sol)", "Needed to generate candidates"],
   ["Score-gap threshold from pilot variability", "Fixed at 5%", "LM-CC is deterministic: no variability"],
   ["Llama-3.1-8B-Instruct for transfer (RQ3)", "Granite 3.3 8B Instruct", "Another family, openly licensed, no access request"],
   ["Bug-fixing and output-prediction tasks not specified", "Planted single-operator bugs; prediction of recorded probe results", "Needed checkable tasks for every version"],
   ["—", "Extended SFT on any version → best version", "Additional model, reported separately"],
  ]),
 "trials": dict(caption="Table 2: Trials on 20 training codebases. Bar set in advance: at least 10 codebases with a valid rewrite more than 5% lower.", widths=[34, 22, 22, 22],
  header=["Rewriter and prompts", "Valid rewrites", "Typical best change", "Codebases > 5% lower"],
  rows=[
   ["Qwen 30B, proposal prompts, raw LM-CC", "61 of 80", "—", "1 of 20"],
   ["Qwen 30B, proposal prompts, code-only", "194", "+0.0%", "2 of 20"],
   ["Qwen 30B, LM-CC prompts, code-only", "130", "−1.6%", "5 of 20"],
   ["ChatGPT, one rewrite, code-only", "19 of 20", "−3.3%", "9 of 20"],
  ]),
 "data": dict(caption="Table 3: Training sets from the 144 training codebases (all sources pooled).", widths=[40, 20, 20, 20],
  header=["Set", "Examples", "Codebases", "Typical gain"],
  rows=[
   ["SFT, as proposed (original → lower version)", "532", "132", "2.9%"],
   ["Extended SFT (any version → best version)", "1,024", "140", "10.2%"],
   ["DPO pairs (lower vs higher version)", "1,326", "140", "16.9% gap"],
  ]),
 "rq1": dict(caption="Table 4: RQ1 on 60 test codebases. Change in code-only LM-CC from the original; an invalid rewrite counts as 0%. Brackets: 95% bootstrap interval.", widths=[24, 12, 12, 14, 38],
  header=["Method", "Valid", "Lower", "> 5% lower", "Mean change [95% CI]"],
  rows=[
   ["Readability prompt", "13", "1", "0", "+0.0% [−0.2, +0.2]"],
   ["LM-CC prompt", "8", "1", "0", "+0.0% [−0.1, +0.2]"],
   ["SFT", "17", "8", "3", "−0.5% [−1.2, −0.1]"],
   ["SFT + DPO", "5", "5", "4", "−0.9% [−1.9, −0.1]"],
   ["Extended SFT", "14", "10", "4", "−0.7% [−1.5, +0.1]"],
  ]),
 "useful_qwen": {'caption': "Table 5: RQ2 (Qwen2.5-Coder-7B). Change in pass rate, in points, on each method's valid rewrites compared with the original code, with 95% bootstrap intervals. n: codebases with a valid rewrite.", 'widths': [25, 8, 22.33, 22.33, 22.34], 'header': ['Method', 'n', 'Feature addition', 'Output prediction', 'Bug fixing'], 'rows': [['Original (pass rate)', '60', '36.2%', '65.7%', '30.4%'], ['Readability prompt', '13', '−1.3 [−5.5, +2.9]', '+0.5 [−3.4, +4.1]', '+1.9 [−9.6, +13.5]'], ['LM-CC prompt', '8', '−0.6 [−7.4, +6.4]', '+0.8 [−2.3, +4.3]', '+12.5 [−4.2, +29.2]'], ['SFT', '17', '−1.2 [−6.2, +5.5]', '−0.9 [−3.5, +1.7]', '−4.9 [−11.8, +1.5]'], ['SFT + DPO', '5', '−2.2 [−6.0, +2.0]', '+0.6 [+0.0, +1.9]', '+16.7 [+0.0, +40.0]'], ['Extended SFT', '14', '+4.1 [+0.0, +8.7]', '+0.2 [−1.8, +1.8]', '+3.6 [−7.7, +14.3]']]},
 "useful_granite": {'caption': "Table 6: RQ3 (Granite 3.3 8B). Change in pass rate, in points, on each method's valid rewrites compared with the original code, with 95% bootstrap intervals. n: codebases with a valid rewrite.", 'widths': [25, 8, 22.33, 22.33, 22.34], 'header': ['Method', 'n', 'Feature addition', 'Output prediction', 'Bug fixing'], 'rows': [['Original (pass rate)', '60', '22.7%', '59.5%', '13.7%'], ['Readability prompt', '13', '+0.4 [−3.3, +3.5]', '−1.0 [−3.6, +1.2]', '−5.1 [−13.5, +1.9]'], ['LM-CC prompt', '8', '−0.8 [−5.6, +4.1]', '+2.0 [+0.0, +3.5]', '−2.1 [−10.4, +7.3]'], ['SFT', '17', '−1.4 [−4.8, +1.8]', '−1.5 [−5.5, +2.6]', '+0.5 [−8.3, +8.8]'], ['SFT + DPO', '5', '−1.9 [−12.2, +8.3]', '−5.6 [−10.0, −1.2]', '−6.7 [−20.0, +3.3]'], ['Extended SFT', '14', '+1.7 [−1.8, +5.0]', '+0.9 [−2.9, +4.7]', '−1.8 [−8.3, +4.2]']]},
}

# Author-year references, from the proposal's bibliography (only those cited here)
REFS = [
 ("chen2026a", "Chen et al.", "2026a", "Silin Chen, Yufei Yang, Xiaodong Gu, et al. Schrödinger's code repository: Have LLMs learned SWE-bench or memorized it? arXiv preprint arXiv:2609.27891, 2026a."),
 ("chen2026b", "Chen et al.", "2026b", "Yang Chen, Shuyang Liu, and Reyhaneh Jabbarvand. Narrowing the complexity gap in the evaluation of large language models. arXiv preprint arXiv:2602.18928, 2026b."),
 ("dettmers2023", "Dettmers et al.", "2023", "Tim Dettmers, Artidoro Pagnoni, Ari Holtzman, and Luke Zettlemoyer. QLoRA: Efficient finetuning of quantized LLMs. In Advances in Neural Information Processing Systems, 2023."),
 ("horikawa2026", "Horikawa et al.", "2026", "Kyogo Horikawa, Kosei Horikawa, Yutaro Kashiwa, et al. Do AI agents really improve code readability? In Proceedings of the 23rd International Conference on Mining Software Repositories, 2026."),
 ("hui2024", "Hui et al.", "2024", "Binyuan Hui et al. Qwen2.5-Coder technical report. arXiv preprint arXiv:2409.12186, 2024."),
 ("jain2025", "Jain et al.", "2025", "Naman Jain, King Han, Alex Gu, et al. LiveCodeBench: Holistic and contamination free evaluation of large language models for code. In International Conference on Learning Representations, 2025."),
 ("le2025", "Le et al.", "2025", "Cuong Chi Le, Minh V. T. Pham, Cuong Duc Van, et al. When names disappear: Revealing what LLMs actually understand about code. arXiv preprint arXiv:2510.03178, 2025."),
 ("mahmud2026", "Mahmud et al.", "2026", "Hasan Najib Mahmud, Shreya Gupta, Isha Chaudhary, et al. A jagged frontier: Evaluating robustness of code agents to semantics-preserving transformations. arXiv preprint arXiv:2608.18389, 2026."),
 ("orvalho2025", "Orvalho & Kwiatkowska", "2025", "Pedro Orvalho and Marta Kwiatkowska. Are large language models robust in understanding code against semantics-preserving mutations? arXiv preprint arXiv:2505.10443, 2025."),
 ("palit2024", "Palit & Sharma", "2024", "Indranil Palit and Tushar Sharma. Generating refactored code accurately using reinforcement learning. arXiv preprint arXiv:2412.18035, 2024."),
 ("peitek2026", "Peitek et al.", "2026", "Norman Peitek, Julia Hess, and Sven Apel. From restructuring to stabilization: A large-scale experiment on iterative code readability refactoring with large language models. arXiv preprint arXiv:2602.21833, 2026."),
 ("shypula2024", "Shypula et al.", "2024", "Alexander Shypula, Aman Madaan, Yimeng Zeng, et al. Learning performance-improving code edits. In International Conference on Learning Representations, 2024."),
 ("trivedi2026", "Trivedi & Schmitt", "2026", "Priyansh Trivedi and Olivier Schmitt. Does code cleanliness affect coding agents? A controlled minimal-pair study. arXiv preprint arXiv:2605.20049, 2026."),
 ("xie2026", "Xie et al.", "2026", "Chen Xie, Xiaodong Gu, Yuling Shi, and Beijun Shen. Rethinking code complexity through the lens of large language models. arXiv preprint arXiv:2602.07882, 2026."),
 ("zhu2026", "Zhu et al.", "2026", "Tongyao Zhu, Wei Hern Lim, and Min-Yen Kan. When models edit too much: On the fidelity of minimal code edits. In Proceedings of the Conference on Empirical Methods in Natural Language Processing, 2026."),
]

if __name__ == "__main__":      # export for the Word builder
    import json, sys
    json.dump(dict(title=TITLE, subtitle=SUBTITLE, header=HEADER, authors=AUTHORS, affil=AFFIL, abstract=ABSTRACT, sections=SECTIONS, tables=TABLES,
                   refs=REFS), open(sys.argv[1], "w"), ensure_ascii=False, indent=0)
