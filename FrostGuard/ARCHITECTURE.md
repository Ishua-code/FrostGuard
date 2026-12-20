# Architecture

## Components and flow
1. **Browser**: Next.js App Router, TypeScript, Tailwind CSS, Lucide icons, Recharts. Uploads are decoded using jsQR in a bounded canvas; no image leaves the browser. Suspicious URLs are displayed as plain text, never an anchor.
2. **Next.js proxy**: server endpoint `/api/frost/[endpoint]` allows only known routes, limits POST body bytes, forwards to a configured backend, no cache, no user-controlled upstream URL. The UI displays connection status from `GET /health`.
3. **Shared Python handler**: validates request shape/length/type and uses the same `dispatch()` in Lambda and the standalone HTTP adapter. Input is never executed or fetched. HTTP adapter has an in-memory request limit.
4. **Risk fusion**: `engine.py` normalizes text, parses at most 30 candidate URLs without network operations, applies weighted heuristics, deduplicates by indicator ID, and caps total score at 100. Low: 0–24; caution: 25–54; high: 55–100. Category rules are independent of score but derived from observed patterns. Safety-warning text is handled conservatively; official domain allowlists prevent some false impersonation indicators.
5. **Local store**: SQLite transactions update scan counters and report counts atomically; report uniqueness is based on campaign digest.
6. **AWS store**: API Gateway REST routes to distinct analysis, report and read Lambda functions. The analysis and report functions use DynamoDB transactions for atomic counter updates. The read function queries the campaigns GSI and scans the small fixed key counter table. All tables use on-demand billing and encryption at rest. Scoped IAM statements grant only specific table operations. Lambda operational logging goes to CloudWatch with 14-day retention.

```mermaid
flowchart TD
  B[Browser] --> Q[Decode QR only if uploaded]
  Q --> P[Next API proxy]
  P --> A[Analyze / Report / Read]
  A --> R[Risk fusion engine]
  A --> M{Execution mode}
  M -->|Local| L[(SQLite)]
  M -->|AWS| D[(DynamoDB)]
  R --> V[Structured risk result]
  V --> B
```

## Campaign metadata
Partition key: 64-character SHA-256 fingerprint derived from normalized/redacted input. Campaign row stores only first_seen, last_seen, first derived category, count, sum of scores, and high-risk count (plus AWS GSI scope). The exposed public view calculates average risk, omits scope and labels verification as community_reported. Fingerprints ignore HTTP URLs' paths, queries and credentials in parsed host-only normalization; numeric strings and recognizable email/secret values are redacted before hashing. Similar text may deliberately merge; obfuscated or rewritten variants may fail to merge. Hashing is not a formal differential privacy guarantee.

Campaign reports are re-analyzed on the backend rather than accepting user-supplied score/category. A single report increments both the campaign and the total-report counter transactionally. A repeated report increases count, not rows; no user identity stored. GSI eventually consistent. Timestamp order reflects the service's processing times, not a forensic timeline.

## Data semantics
- A scan is counted on successful analysis (not a report or page load).
- A report is a separate action; only caution/high results are accepted.
- Category counts are per successful scan; multiple categories may make their sum larger than scan count. The UI excludes the "No scam pattern detected" category from suspicious category chart.
- Community counts are user submissions, not independently verified incidents or unique people.
- The stats table contains a bounded set of risk/categorical counters.

## Configuration
- `FROSTGUARD_API_URL`: server-side frontend proxy base URL.
- `FROSTGUARD_MODE`: backend local or aws (set by local runner or SAM).
- `FROSTGUARD_DB`: local SQLite file path, optional.
- `CAMPAIGN_TABLE`, `STATS_TABLE`: Lambda environment references.
- `ALLOWED_ORIGIN`: direct API CORS origin, does not enforce authentication.
- `engine.WEIGHTS`: default risk weights; `analyze(..., weights={...})` supports trusted programmatic overrides. Public Analyze does not accept arbitrary weights.
