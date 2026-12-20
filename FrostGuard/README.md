# FrostGuard — Festive Threat Intelligence & Scam Protection Platform

**Team APFORD_Z · WeMakeDevs Winter Hacks × AWS Builder Center**

> Celebrate the season. Not the scam.

FrostGuard is an explainable, privacy-conscious festive scam scanner for URLs, messages, email, shopping offers and QR payloads. Christmas and New Year shopping create opportunities for fake voucher campaigns, parcel impersonation, charity fraud and payment scams. General-purpose security tools can be difficult to interpret. FrostGuard turns suspicious patterns into readable signals and concrete safety actions.

## What works

- Universal scam scanner with six explicit modes plus universal detection.
- Local browser QR image decoding using jsQR; no navigation to encoded links.
- A Python weighted risk fusion engine with configurable weights, one contribution per signal, scores clamped to 0–100, seven seasonal/phishing categories, explanations and limitations.
- Anonymous reports to SQLite locally or DynamoDB in AWS mode. SHA-256 campaign grouping, atomic counter updates, first/last seen, average risk and high-risk count.
- Real dashboard statistics: total successful scans, high-risk count, reports, distribution, categories, recent campaigns, connection status.
- Next.js frontend with five responsive pages, accessible controls and reduced-motion support.
- SAM infrastructure: three Lambda functions, API Gateway REST, two DynamoDB tables, a recent-campaign index, throttling, CORS, scoped data permissions, CloudWatch Lambda logs and log retention.
- No AI API, Bedrock, external reputation lookup or paid subscription needed for core operation.

## Architecture

```mermaid
flowchart LR
  U[Browser / Next.js UI] -->|Paste text| P[Next.js fixed-path API proxy]
  QR[QR image] -->|jsQR browser-only decode| U
  P -->|Local mode| L[Python HTTP adapter]
  L --> E[Shared Python risk engine]
  L --> S[(SQLite: aggregates)]
  P -->|AWS mode| A[API Gateway REST]
  A --> F[Lambda: analyze / report / read]
  F --> E
  F --> D[(DynamoDB campaigns + statistics)]
  F --> C[CloudWatch logs]
```

The proxy forwards only a fixed set of API routes to an operator-configured backend URL. It never uses the submitted content as a fetch target. Both modes call the same Python handler. Cloud mode is displayed only when the health endpoint reports AWS mode and can read its stats table.

## Prerequisites

- Python 3.12 recommended.
- Node.js 22+ and npm (verified with Node 24).
- AWS deployment only: AWS CLI configured, AWS SAM CLI, and permission to create CloudFormation, IAM, Lambda, API Gateway, DynamoDB, CloudWatch Logs and deployment artifacts. No AWS credentials needed locally.

## Run locally (no AWS credentials)

From the repository root:

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd backend
python local.py
```

Leave this terminal running. In a second terminal, from the root:

```bash
cd frontend
npm ci
npm run dev
```

Visit **http://localhost:3000**. The local API listens at **http://127.0.0.1:8000**. On the sidebar, check **Local development / Python · SQLite**.

Production UI build:

```bash
cd frontend
npm run build
npm start
```

If desired, set `FROSTGUARD_DB=/path/to/frostguard.sqlite3` before starting the local API. The default local database is created in the backend directory; it is excluded from version control. The project does not seed dashboard statistics.

## Test & evaluate

From the repository root with the virtual environment activated:

```bash
python -m pytest -q
python backend/evaluate.py
cd frontend
npm ci
npm run typecheck
npm run build
```

The synthetic demonstration dataset contains 24 labelled cases at `backend/data/demo_dataset.json`; `backend/data/evaluation_results.json` contains actual predictions from the selected threshold. This is an illustrative dataset, not an independent or representative evaluation. Reevaluate before claiming performance. Read `TEST_RESULTS.md` for execution evidence and reproducible HTTP/browser smoke tests. The synthetic QR fixture is `demo/synthetic-qr.png`; upload it in FrostGuard, not a payment app.

## Deploy AWS backend (requires your approval and configured AWS account)

In a terminal with Python 3.12 and AWS CLI and SAM available:

```bash
aws sts get-caller-identity
sam validate --lint --template-file template.yaml --region us-east-1
sam build --template-file template.yaml --region us-east-1
sam deploy --guided --region us-east-1
```

Guided settings: stack name `frostguard`, region `us-east-1` (or your preferred region), AllowedOrigin `http://localhost:3000` for local UI, confirm changes, allow SAM to create IAM roles, save config as desired. Review the proposed resources and potential charges before confirming. The API is intentionally public and throttled for the demo; do not use it for production without stronger abuse protection/authentication as appropriate.

After successful deployment:

```bash
aws cloudformation describe-stacks --stack-name frostguard --region us-east-1 --query 'Stacks[0].Outputs[?OutputKey==`ApiUrl`].OutputValue' --output text
```

Set the returned URL (including `/Prod`) in `frontend/.env.local`:

```dotenv
FROSTGUARD_API_URL=https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/Prod
```

Restart Next.js. Open the scanner; confirm **AWS connected / Lambda · DynamoDB**. Verify API health independently:

```bash
curl https://YOUR_API_ID.execute-api.us-east-1.amazonaws.com/Prod/health
```

The frontend can be hosted anywhere that supports a Next.js server (not a static-only export); configure the same server-side environment variable. If calling the REST API directly from a different frontend origin, redeploy with the exact `AllowedOrigin` value.

### SAM local testing

With Docker and SAM installed, run a Lambda invocation in local mode without AWS services:

```bash
sam build
sam local invoke AnalyzeFunction --event events/analyze.json --env-vars events/local-env.json
```

The local invocation overrides AWS storage with SQLite inside the container. Do not use isolated Lambda containers as a persistent local dashboard database; use the Python HTTP adapter for the complete local workflow. To test the cloud storage adapter, the automated Moto tests run against an in-process DynamoDB mock. Live AWS testing requires actual deployed resources.

### Cleanup & costs

DynamoDB uses on-demand billing; Lambda and API Gateway charge by usage, and CloudWatch log retention is 14 days. Free usage eligibility varies. No automatic deployment is performed by this repository or its CI. Remove the stack when finished (this deletes its data):

```bash
sam delete --stack-name frostguard --region us-east-1
```

## Endpoints

| Method | Path | Behavior |
|---|---|---|
| POST | /analyze | Accepts `{"content":"…","input_type":"sms"}`; returns score, risk, categories, signals, actions, limits, version |
| POST | /report | Re-analyzes content and reports a caution/high-risk campaign; returns fingerprint metadata and duplicate flag |
| GET | /campaigns | Returns up to 50 recent anonymous campaigns (GSI is eventually consistent in AWS) |
| GET | /stats | Real aggregate scan/report counts, risk and categories |
| GET | /health | Verifies stats storage availability, returns actual mode and engine version |

Input types: `auto`, `url`, `sms`, `whatsapp`, `email`, `offer`, `qr`.

Example local request:

```bash
curl -X POST http://127.0.0.1:8000/analyze -H 'Content-Type: application/json' -d '{"content":"Congratulations! Claim a FREE Christmas voucher. Enter OTP now.","input_type":"sms"}'
```

## Privacy, limitations and future work

The application transmits only text submitted for analysis and stores derived counters, not raw messages. QR images stay in-browser. The backend does not resolve DNS, expand shorteners, visit URLs, check sender identity, or independently verify threats. Hashes are grouping fingerprints, not anonymization guarantees against guessing; campaign reports can be repeated and crowd counts are not verified. A legitimate payment QR, internationalized domain or urgent message can trigger indicators. Unknown malicious URLs or subtle social engineering can be missed. No live reputation or malware detection, no attribution, no guarantee of safety. See SECURITY.md for the threat model.

Potential next steps: multilingual patterns (including Tamil), public-suffix-aware domain matching, reputation checks using privacy-conscious domain-only lookups, audited moderation, authenticated or abuse-resistant reporting, distributed counters, and optional Bedrock explanations constrained by the deterministic engine.

**Deployment status:** local mode and offline AWS configuration/build validation only unless explicitly deployed and tested with your account.
