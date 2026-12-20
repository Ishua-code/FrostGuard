# FrostGuard — under 3-minute demo (target 2:45)

**Before recording:** start both services, verify mode in the sidebar. If AWS has been deployed, show actual AWS-connected status and briefly open the deployed Lambda/DynamoDB resources. Otherwise explicitly state local mode and validated AWS SAM configuration; do not imply cloud deployment. Keep the sample QR file ready. All messages in the demo are synthetic. No real links are opened.

| Time | Presenter / screen |
|---|---|
| 0:00–0:20 | Landing. "This festive season, fake vouchers, delivery messages and QR scams exploit excitement and urgency. FrostGuard helps people decide before they trust. We are Team APFORD_Z." |
| 0:20–0:55 | Scanner. Click Christmas voucher example, Analyze. "This is not a blacklist. Our Python risk engine combines independent, deduplicated weighted indicators: fake reward, urgency, credential request and brand-like domain. The score and individual explanations tell users why to pause." Show category, score and advice. |
| 0:55–1:15 | Change to benign greeting, Analyze. "A friendly holiday greeting has few indicators. Low risk is not a safety guarantee; we never visit these URLs." |
| 1:15–1:35 | Switch to QR code, upload the synthetic QR, Analyze. "The image is decoded entirely in the browser. We never automatically open the payment destination. This pattern is flagged for independent verification." |
| 1:35–1:58 | Return to suspicious voucher and scan. Click Report anonymously. "Unlike raw message collection, Community Shield stores only derived metadata and a SHA-256 campaign fingerprint. Repeat the same example once to show duplicate grouping and atomic count updates." |
| 1:58–2:19 | Community Shield and dashboard. "Here are actual recorded counts and category distributions, not fabricated charts. Community reports are explicitly unverified. Current backend mode is displayed." |
| 2:19–2:45 | About & AWS architecture. "Next.js sends text to API Gateway and Lambda, which run the same deterministic engine. DynamoDB transactions aggregate anonymous reports; CloudWatch captures operational logs. Local development uses SQLite. No Bedrock or external service is required. FrostGuard: celebrate the season, not the scam." |

Do not claim a live AWS deployment if it has not been performed. Do not claim a synthetic example evaluation proves real-world performance.
