# FrostGuard — Festive Threat Intelligence & Scam Protection Platform

**Team:** APFORD_Z
**Event:** WeMakeDevs Winter Hacks in collaboration with AWS Builder Center

FrostGuard helps ordinary users recognize seasonal scams before interacting with suspicious text, offers, links or QR codes. Its deterministic Python risk-fusion engine explains a 0–100 score using configurable rules, deduplicated signal contributions and human-readable actions. It identifies Christmas voucher scams, New Year giveaways, fraudulent shopping offers, delivery impersonation, QR payment requests, charity impersonation and generic phishing. It never visits submitted destinations or automatically opens QR codes.

The Community Shield groups anonymous reports with SHA-256 campaign fingerprints and transactionally updates aggregate counts, timestamps and risk statistics. The dashboard visualizes actual data rather than seeded statistics. Privacy-conscious design means raw messages and QR images are not persisted; contributors see the difference between heuristics, community reports, and verified threats.

The AWS SAM architecture integrates API Gateway REST, three Python Lambda functions, DynamoDB for transactional campaign aggregation and statistics, and CloudWatch logging. Local development works with the same engine and SQLite. AWS mode is explicitly displayed only when the API health endpoint confirms it. The repository includes tests, a labelled synthetic dataset, CI and deployment instructions.

**Innovation:** readable, seasonal, explainable multi-signal risk assessment + privacy-aware community campaign grouping.

**Impact:** people can pause, verify independently and recognize recurring festive scam patterns without requiring security expertise or sharing their private messages publicly.

**Honesty:** heuristic results and community reports are not confirmed threats. The labelled dataset is illustrative, not an independent benchmark. AWS has not been deployed unless separately verified in the target account.
