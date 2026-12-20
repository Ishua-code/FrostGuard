# Verification results

Executed in an isolated development workspace with Python 3.12.16, Node.js 24.24.0, npm 11.21.3, AWS SAM CLI 1.175.0 and Chromium 158.0.8127.0.

## Automated backend tests
```
37 passed in 2.58s
```

Tests cover benign festive messages, suspicious Christmas voucher and fake delivery content, obfuscated URLs, Unicode/Punycode and official-domain false positives, empty/invalid/oversized input, malformed URLs, score boundaries, deduplicated indicators, QR payments, configurable weights, SHA-256 normalization, duplicate report handling, concurrent local atomic updates, API and Lambda-proxy event validation, and transaction/campaign-index behavior through an in-process Moto DynamoDB emulator.

## Synthetic dataset (not a real-world benchmark)
Dataset: `backend/data/demo_dataset.json`, 24 invented examples; 12 benign and 12 suspicious. Positive classification for evaluation = score >= 25.

| | Predicted suspicious | Predicted benign |
|---|---:|---:|
| Labelled suspicious | 12 | 0 |
| Labelled benign | 0 | 12 |

24/24 examples matched the supplied labels (100% on this synthetic illustrative set). These examples were selected to demonstrate the implemented rules; the result does **not** establish real-world accuracy, recall, precision, coverage, or a security guarantee. Individual predictions and categories are in `backend/data/evaluation_results.json`.

## Build and AWS configuration
- `npm run typecheck`: passed.
- `npm run build`: production build passed, including all five pages and the dynamic API proxy; rerun after UI chart animation fix.
- `sam validate --lint --template-file template.yaml --region us-east-1`: valid SAM template.
- `sam build`: succeeded, producing three Lambda artifacts. Final cached build confirmed source matches the final engine.
- DynamoDB emulator transaction and recent-campaign query test passed as part of pytest.
- No live AWS stack was deployed; no live IAM, API Gateway throttling, CloudWatch or DynamoDB resources were exercised. Docker-backed SAM local invocation was not run in this environment.

## Actual local HTTP smoke test
Production Next.js server and local Python HTTP server started together on a fresh SQLite test database. Test script `scripts/api-smoke.py` verified:
- All five rendered pages returned HTTP 200 and expected headings.
- Live health reported local/SQLite.
- High risk analysis, report submission, duplicate campaign update, benign scan, QR payment scan.
- Stats and campaign list read through the Next.js proxy.
- Observed counts: three analyses, one high risk, two reports; one each low, caution and high. Two reports merged to one campaign when differing only in sensitive URL query values.
- A separate jsQR check successfully decoded the provided synthetic QR image.

## Actual browser smoke test
Ran `scripts/browser-smoke.mjs` against the final production build in Chromium. All nine checks passed:
1. Landing page renders.
2. Synthetic voucher analyzed as high risk.
3. Anonymous report submitted.
4. Benign greeting analyzed as low risk.
5. QR image upload decoded in browser and analyzed as a payment pattern.
6. Reported campaign visible.
7. Actual live dashboard statistics, visible pie/bar chart marks and campaign table.
8. About/AWS architecture page renders.
9. Mobile scanner fits a 390px viewport without horizontal overflow.

Desktop screenshots of all five pages and a mobile scanner screenshot were visually inspected. Chart animation was disabled and charts retested so the complete values render immediately. Test data and browser screenshots are not seeded or bundled into the live database.

## Reproduce browser and HTTP checks
Start both local services using separate terminals and a fresh test database, then:
```bash
python scripts/api-smoke.py
FROSTGUARD_FRONTEND_URL=http://127.0.0.1:3000 FROSTGUARD_QR_FILE=demo/synthetic-qr.png node scripts/browser-smoke.mjs
```
The browser script needs Node.js 22+ and a working Chromium/Chrome binary; set CHROMIUM_BIN if the default 'chromium' command does not exist. Use a fresh local DB for a clean demo. These smoke tests make real analysis/report calls to the configured local API, thus increment test counts.

## Outstanding checks
Account-authorized live AWS deployment and smoke test; independent dataset evaluation; production-grade threat feed, abuse prevention and security review; recording/uploading the actual hackathon video. No costs were incurred by deploying cloud resources.
