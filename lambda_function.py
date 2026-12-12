"""AWS Lambda handler: sends a prompt to Cerebras Inference and returns the answer with timing.

Environment variables:
  SECRET_ID  name or ARN of the Secrets Manager secret holding the Cerebras API key (plain string)
  MODEL      Cerebras model ID (default: qwen-3.8-27b; any ID from the Cerebras model catalog)
Runtime: Python 3.12, timeout 30 s. Uses only the standard library and boto3 (built into Lambda).
"""
import json
import os
import time
import urllib.error
import urllib.request

import boto3

API_URL = "https://api.cerebras.ai/v1/chat/completions"
_secret = None


def _api_key():
    global _secret
    if _secret is None:  # fetched once per container, reused on warm starts
        _secret = boto3.client("secretsmanager").get_secret_value(
            SecretId=os.environ["SECRET_ID"])["SecretString"].strip()
    return _secret


def handler(event, context):
    try:
        prompt = json.loads(event.get("body") or "{}").get("prompt", "Hello!")
    except json.JSONDecodeError:
        return {"statusCode": 400, "body": json.dumps({"error": "Body must be JSON: {\"prompt\": \"...\"}"})}

    payload = {
        "model": os.environ.get("MODEL", "qwen-3.8-27b"),
        "messages": [{"role": "user", "content": prompt}],
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {_api_key()}",
            "Content-Type": "application/json",
            "User-Agent": "aws-community-day-demo/1.0",
        },
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            out = json.load(r)
    except urllib.error.HTTPError as e:
        return {"statusCode": e.code, "body": json.dumps({"error": e.read().decode(errors="replace")})}
    secs = time.time() - t0

    tokens = (out.get("usage") or {}).get("completion_tokens", 0)
    result = {
        "answer": out["choices"][0]["message"]["content"],
        "model": payload["model"],
        "completion_tokens": tokens,
        "seconds": round(secs, 2),
        "tokens_per_sec": round(tokens / secs) if secs > 0 and tokens else None,
    }
    print(json.dumps({k: v for k, v in result.items() if k != "answer"}))  # goes to CloudWatch Logs
    return {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": json.dumps(result)}
