"""Local model files and vLLM servers. A model is 'org/name@revision', pinned so a run can be repeated."""
import os, sys, time, json, secrets, subprocess, contextlib, urllib.request

def local(spec):
    """Download (once) and return the local folder of a pinned model."""
    from huggingface_hub import snapshot_download
    repo, rev = spec.split("@"); return snapshot_download(repo, revision=rev, ignore_patterns=["*.bin", "*.pth", "original/*", "*.gguf"])

def gpu_mib():
    """(used, total) MiB of GPU 0"""
    used, total = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"], text=True).split("\n")[0].split(",")
    return int(used), int(total)

def wait_free(limit=3000, tries=60):
    """A stopped process can hold GPU memory for a while: wait until it is released before starting the next model."""
    for _ in range(tries):
        if gpu_mib()[0] < limit: return
        time.sleep(3)
    raise RuntimeError(f"GPU still has {gpu_mib()[0]} MiB in use: another job is using it")

def key():
    """The API key the local server and fixi_lib.llm share (kept in $FIXI/key)."""
    from fixi_lib.llm import FIXI
    p = os.path.join(FIXI, "key")
    if not os.path.exists(p):
        os.makedirs(FIXI, exist_ok=True); fd = os.open(p, os.O_WRONLY | os.O_CREAT, 0o600); os.write(fd, secrets.token_urlsafe(24).encode()); os.close(fd)
    return open(p).read().strip()

@contextlib.contextmanager
def server(spec, name, port, gpu_fraction, max_len, log, extra=()):
    """Serve a model on 127.0.0.1:port under `name` while the block runs; stop it and wait for the GPU afterwards."""
    wait_free(); path = local(spec); k = key(); os.environ["FIXI_PORT"] = str(port)
    cmd = [os.path.join(os.path.dirname(sys.executable), "vllm"), "serve", path, "--served-model-name", name, "--host", "127.0.0.1", "--port", str(port),
           "--gpu-memory-utilization", f"{gpu_fraction:.3f}", "--max-model-len", str(max_len), "--enable-prefix-caching", *extra]
    p = subprocess.Popen(cmd, stdout=open(log, "a"), stderr=subprocess.STDOUT, env={**os.environ, "VLLM_API_KEY": k, "HF_HUB_OFFLINE": "1"})
    try:
        for _ in range(400):
            if p.poll() is not None: raise RuntimeError(f"model server for {name} stopped; see {log}")
            try:
                r = urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/models", headers={"Authorization": f"Bearer {k}"}), timeout=3)
                if name in r.read().decode(): break
            except OSError: pass
            time.sleep(3)
        else: raise RuntimeError(f"model server for {name} did not start; see {log}")
        print(f"  server up: {name}", flush=True); yield
    finally:
        p.terminate()
        try: p.wait(60)
        except subprocess.TimeoutExpired: p.kill(); p.wait()
        wait_free()
