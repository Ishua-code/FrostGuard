# Security and responsible use

FrostGuard is an educational heuristic scanner, not a verified threat intelligence service, endpoint security product or substitute for independent verification.

## Controls
- Content length 4,000 characters; HTTP body budget 24,000 bytes; max 30 parsed URL candidates; QR image input capped at 8 MB and decoded in a bounded canvas.
- No active URL access, DNS, redirections, script execution, or automatic navigation. The HTTP proxy only accesses the operator-configured API origin and known endpoint paths.
- No raw messages, QR images, credentials, or raw URL/query fields are written to database or logs. Text is processed transiently when requested. Do not submit credentials; the UI warns against it.
- Frontend React rendering escapes text, with no untrusted HTML insertion. API outputs derive from static rule names and numeric metrics. JSON errors avoid reflecting input. No-store API responses.
- DynamoDB on-demand encryption at rest, narrowly scoped data permissions, API Gateway stage throttling, local per-client rate limit and 14-day Lambda log retention. The SAM standard execution role includes CloudWatch log permissions.
- No secrets included. Configure AWS via AWS CLI/SSO, not committed credentials. Separate deployment privilege from runtime roles.
- Report integrity: server recomputes risk/category/fingerprint; counters updated in transactions, not a read-modify-write race.

## Threat model and remaining risks
| Threat | Mitigation / residual risk |
|---|---|
| SSRF via submitted link | No backend network operation based on input; configured proxy origin is trusted operator configuration. |
| XSS or malicious QR | Plain-text rendering, no automatic navigation; decoded text only sent after explicit analysis. |
| Sensitive message leakage | No raw persistence; input still transiently passes through app and infrastructure. Do not turn on request body logging. |
| Report spam and poisoning | Request throttling and minimum caution threshold, no auth. A determined attacker can create/flood campaigns. Strengthen with WAF, quotas, moderation or proof-of-work before production. |
| Fingerprint collisions/guessing | SHA-256; normalization can intentionally merge similar campaigns. Guessable templates can be precomputed. Not an anonymization guarantee. |
| False positives/negatives | Heuristic indicators and scores are not confirmed malicious. Unicode, payment QR and shorteners may be legitimate; low score does not establish safety. |
| Cost abuse | Throttle demo API; AWS spend can still occur. Set billing budget alerts and delete stack after judging. |
| Availability and concurrency | Transactions protect counters; transient transaction errors return 503 for retry. Hot keys and GSI scope limit scale. |
| Sensitive exception logging | Handler logs exception type only, not raw body. |
| Open public API | CORS is browser behavior, not auth. Public route callers can submit requests. Rate limits are not an identity system. |

## Responsible disclosure
For any security flaw discovered in this demo, privately notify the project team before public disclosure. Never submit real personal data or credentials in demonstration examples.
