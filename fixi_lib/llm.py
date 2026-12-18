"""Cached async client for the local vLLM server. Cache makes every job resumable."""
import asyncio, hashlib, json, os, time
from openai import AsyncOpenAI
FIXI = os.environ.get("FIXI", "/scratch/qvo/fixi")

class LLM:
    def __init__(self, model, cache, conc=32):
        self.model, self.path, self.conc, self.c = model, cache, conc, {}
        if os.path.exists(cache):
            for l in open(cache):
                try: r = json.loads(l); self.c[r["k"]] = r
                except Exception: pass
        self.usage = [0, 0]; self.calls = 0
    async def _one(self, cl, sem, f, p, n, temp, mt):
        k = hashlib.sha256(json.dumps([self.model, p, n, temp, mt]).encode()).hexdigest()[:24]
        if k in self.c: return self.c[k]
        async with sem:
            try: r = await cl.chat.completions.create(model=self.model, messages=[{"role": "user", "content": p}], n=n, temperature=temp, top_p=0.95, max_tokens=mt, seed=int(k[:7], 16))
            except Exception as e:
                if "maximum context" in str(e) or "400" in str(e)[:20]: return {"k": k, "out": [], "fin": [], "pt": 0, "ct": 0, "err": str(e)[:200]}
                raise
        d = {"k": k, "out": [c.message.content or "" for c in r.choices], "fin": [c.finish_reason for c in r.choices], "pt": r.usage.prompt_tokens, "ct": r.usage.completion_tokens}
        self.usage[0] += d["pt"]; self.usage[1] += d["ct"]; self.calls += n
        self.c[k] = d; f.write(json.dumps(d) + "\n"); f.flush(); return d
    def batch(self, prompts, n=1, temp=0.7, mt=2048):
        async def go():
            cl = AsyncOpenAI(base_url=f"http://127.0.0.1:{os.environ.get('FIXI_PORT', 18431)}/v1", api_key=open(FIXI + "/key").read().strip(), timeout=900, max_retries=2)
            sem = asyncio.Semaphore(max(1, self.conc // n))
            with open(self.path, "a") as f: return await asyncio.gather(*[self._one(cl, sem, f, p, n, temp, mt) for p in prompts])
        t = time.time(); c0, u0 = self.calls, self.usage[1]; r = asyncio.run(go()); dt = time.time() - t
        print(f"  [llm {self.model}] {len(prompts)}x{n}: {self.calls-c0} new gens, {self.usage[1]-u0} tok, {dt:.0f}s, {(self.usage[1]-u0)/max(dt,.01):.0f} tok/s", flush=True)
        return r
