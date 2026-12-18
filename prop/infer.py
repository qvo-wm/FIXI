"""One rewrite per codebase from the 1.5B model, greedy (the proposal: each method makes one candidate per program).
METHOD: readable | lmcc_prompt  (base model, prompted)  or  any name with --adapter DIR (trained rewriter)
python prop/infer.py SET METHOD [--adapter DIR]"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fixi_lib import prompts as P
from prop.data import prompt as trained_prompt
from prop.rewrite import ask as rewrite_ask
FIXI = os.environ.get("FIXI", "/scratch/qvo/fixi")
BASE = f"{FIXI}/hf/hub/models--Qwen--Qwen2.5-Coder-1.5B-Instruct/snapshots/2e1fd397ee46e1388853d2af2c993145b0f1098a"   # same as prop/train.py
def ask(method, files):
    if method == "readable": return P.REWRITE.format(code=P.show(files), style=P.STYLES["readable"], fmt=P.fmt("whole", files))
    if method == "lmcc_prompt": return rewrite_ask(files, "combined", aim=True)
    return trained_prompt(files)
def generate(C, method, adapter=None, base=None, mem=0.45, lora_rank=16):
    """One greedy rewrite per codebase -> {id: {"text", "fin"}}"""
    from vllm import LLM, SamplingParams; from vllm.lora.request import LoRARequest
    llm = LLM(base or BASE, dtype="bfloat16", max_model_len=24576, gpu_memory_utilization=mem, enable_lora=bool(adapter), max_lora_rank=lora_rank, seed=0)
    O = llm.chat([[{"role": "user", "content": ask(method, c["files"])}] for c in C], SamplingParams(temperature=0, max_tokens=12000), lora_request=LoRARequest(method, 1, adapter) if adapter else None)
    return {c["id"]: dict(text=o.outputs[0].text, fin=o.outputs[0].finish_reason) for c, o in zip(C, O)}
if __name__ == "__main__":
    tag, method = sys.argv[1:3]; ad = sys.argv[sys.argv.index("--adapter") + 1] if "--adapter" in sys.argv else None; D = f"{FIXI}/data/prop"; C = json.load(open(f"{D}/{tag}.json"))
    R = generate(C, method, ad, mem=float(os.environ.get("MEM", 0.45))); json.dump(R, open(f"{D}/gen_{tag}_{method}.json", "w")); print("GEN", tag, method, len(R), "cut off:", sum(r["fin"] == "length" for r in R.values()))
