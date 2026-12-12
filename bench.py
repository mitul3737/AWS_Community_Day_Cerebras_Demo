"""Local speed check: streams one answer from Cerebras and prints real token counts and speed.

  pip install --upgrade cerebras_cloud_sdk
  export CEREBRAS_API_KEY="..."          # Windows PowerShell: $env:CEREBRAS_API_KEY="..."
  python bench.py "Write a FastAPI app with user login and explain each part" [model-id]
"""
import os
import sys
import time

from cerebras.cloud.sdk import Cerebras

prompt = sys.argv[1] if len(sys.argv) > 1 else "Write a FastAPI app with user login and explain each part."
model = sys.argv[2] if len(sys.argv) > 2 else "qwen-3.8-27b"

client = Cerebras(api_key=os.environ.get("CEREBRAS_API_KEY"))

t0 = time.time()
first_any = None      # first token of any kind (including hidden reasoning, if the model sends it)
first_text = None     # first visible answer text
usage = None
chunks = 0

stream = client.chat.completions.create(
    model=model, messages=[{"role": "user", "content": prompt}], stream=True)
for chunk in stream:
    chunks += 1
    if getattr(chunk, "usage", None):          # the final chunk carries the real token counts
        usage = chunk.usage
    if not chunk.choices:
        continue
    delta = chunk.choices[0].delta
    text = getattr(delta, "content", None)
    reasoning = getattr(delta, "reasoning", None) or getattr(delta, "reasoning_content", None)
    if (text or reasoning) and first_any is None:
        first_any = time.time() - t0
    if text:
        if first_text is None:
            first_text = time.time() - t0
        print(text, end="", flush=True)
total = time.time() - t0

print("\n\n--- results ---")
print(f"model:                    {model}")
print(f"time to first token:      {first_any:.2f} s" if first_any is not None else "time to first token:      n/a")
if first_text is not None and first_any is not None and first_text - first_any > 0.05:
    print(f"time to first answer text:{first_text:.2f} s  (the model was reasoning before it wrote)")
print(f"total time:               {total:.2f} s")
tokens = getattr(usage, "completion_tokens", None) if usage else None
if tokens:
    print(f"completion tokens:        {tokens}")
    print(f"end-to-end tokens/sec:    {tokens / total:.0f}   (same method as the Lambda demo)")
    if first_any is not None and total > first_any:
        print(f"generation tokens/sec:    {tokens / (total - first_any):.0f}   (after the first token arrives)")
else:
    print(f"stream chunks:            {chunks}  (no token count returned; chunks can hold many tokens each)")
