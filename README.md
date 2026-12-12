# Cerebras meets AWS: demo code

Demo for "Building Ultra-Fast AI Apps: Cerebras Inference Meets AWS", AWS Community Day Bangladesh 2026.

| File | What it is |
|---|---|
| `bench.py` | Runs on your laptop: streams one answer and prints time to first token and tokens/sec |
| `show.py` | Turns the Lambda JSON into the same kind of text: the answer, then tokens/sec |
| `template.yaml` | CloudFormation: creates everything on AWS in one step (recommended) |
| `lambda_function.py` | The same Lambda code as a separate file, if you set it up by hand |

## 1. Raw speed on your laptop
    pip install --upgrade cerebras_cloud_sdk

    # macOS / Linux
    export CEREBRAS_API_KEY="your key from cloud.cerebras.ai"
    python bench.py "Plan a 3-day trip to Sylhet"

    # Windows PowerShell
    $env:CEREBRAS_API_KEY = "your key from cloud.cerebras.ai"
    python bench.py "Plan a 3-day trip to Sylhet"

Run the command in the terminal.
![alt text](Images/image-11.png)
## 2. Set up AWS in one step (CloudFormation, about 3 minutes)
1. AWS Console → choose a Region (for example Asia Pacific (Singapore)) → CloudFormation → Create stack → With new resources.
2. Upload a template file → `template.yaml` → Next.

![alt text](Images/image.png)
3. Stack name: `cerebras-demo`. Paste your Cerebras API key in **CerebrasApiKey** (hidden, stored in Secrets Manager). Leave ModelId or change it.


![alt text](Images/image-1.png)
![alt text](Images/image-2.png)

4. Next → Next → tick "I acknowledge that AWS CloudFormation might create IAM resources" → Submit.
![alt text](Images/image-3.png) 
![alt text](Images/image-4.png)
![alt text](Images/image-5.png)

5. When the status is CREATE_COMPLETE, open the **Outputs** tab and copy **FunctionUrl**.
![alt text](Images/image-6.png)
![alt text](Images/image-8.png)

It creates: a Secrets Manager secret (your key), an IAM role that can read only that secret, the Lambda function, and a public function URL.

## 3. Call it
Paste the FunctionUrl from the stack Outputs, then call it.

    # macOS / Linux
    export FUNCTION_URL="https://xxxx.lambda-url.region.on.aws/"
    curl -s "$FUNCTION_URL" -H "Content-Type: application/json" -d '{"prompt":"Plan a 3-day trip to Sylhet"}' | python show.py

    # Windows PowerShell
    $env:FUNCTION_URL = "https://xxxx.lambda-url.region.on.aws/"
    $r = Invoke-RestMethod -Method Post -Uri $env:FUNCTION_URL -ContentType "application/json" -Body '{"prompt":"Plan a 3-day trip to Sylhet"}'
    $r.answer
    Write-Host "`n--- results ---"
    Write-Host "model:                    $($r.model)"
    Write-Host "total time:               $($r.seconds) s"
    Write-Host "completion tokens:        $($r.completion_tokens)"
    Write-Host "end-to-end tokens/sec:    $($r.tokens_per_sec)"

`curl` alone prints one JSON line, so the itinerary shows up as `\n` instead of paragraphs. `show.py` prints the answer with real line breaks, then model, time, and tokens/sec. The same numbers go to CloudWatch Logs
(Lambda → the function → Monitor → View CloudWatch logs).
![alt text](Images/image-10.png)

## 4. After the talk: clean up
CloudFormation → `cerebras-demo` → **Delete**. This removes the public URL, the function and the secret.
The function URL is public while it exists, so anyone with the link can spend your Cerebras credits.

## Manual setup (instead of step 2)
1. Secrets Manager: store a new secret, "Other type of secret", Plaintext = your API key only.
2. Lambda: create function, Python 3.12, paste `lambda_function.py`, handler `lambda_function.handler`.
3. Configuration: timeout 30 s; environment variables `SECRET_ID=<secret name>` and optionally `MODEL`.
4. Permissions: give the function's role `secretsmanager:GetSecretValue` on that one secret.
5. Function URL: create one with auth type NONE.
