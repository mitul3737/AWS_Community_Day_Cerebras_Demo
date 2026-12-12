"""Print a Lambda demo response as text: the answer, then the timing line.

The function URL returns one JSON object. Inside it, the itinerary is a string
with \\n escapes, so a raw curl prints those backslashes instead of line breaks.

  curl -s "$FUNCTION_URL" -H "Content-Type: application/json" \
    -d '{"prompt":"Plan a 3-day trip to Sylhet"}' | python show.py
"""
import json
import sys

raw = sys.stdin.read()
try:
    data = json.loads(raw)
except json.JSONDecodeError:
    sys.stdout.write(raw)
    if raw and not raw.endswith("\n"):
        print()
    sys.exit(1)

if "error" in data and "answer" not in data:
    print(data["error"])
    sys.exit(1)

print(data.get("answer", "").rstrip())
print("\n--- results ---")
if data.get("model"):
    print(f"model:                    {data['model']}")
if data.get("seconds") is not None:
    print(f"total time:               {data['seconds']} s")
if data.get("completion_tokens") is not None:
    print(f"completion tokens:        {data['completion_tokens']}")
if data.get("tokens_per_sec") is not None:
    print(f"end-to-end tokens/sec:    {data['tokens_per_sec']}")
