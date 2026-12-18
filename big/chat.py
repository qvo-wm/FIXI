"""Small async client for our own vLLM server (local to the job, key protected)."""
import os
from openai import AsyncOpenAI
FIXI = os.environ.get("FIXI", "/scratch/qvo/fixi")
def client(): return AsyncOpenAI(base_url=f"http://127.0.0.1:{os.environ.get('FIXI_PORT', '18431')}/v1", api_key=open(FIXI + "/key").read().strip(), timeout=900, max_retries=3)
