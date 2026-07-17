# Public Bhoonidhi client review

Reviewed **2026-07-18**. The official [Bhoonidhi API specification](https://bhoonidhi.nrsc.gov.in/bhoonidhi-api/) is the contract for this project; public repositories are implementation references, not authoritative API documentation.

| Repository | What it demonstrates | License finding | Decision |
| --- | --- | --- | --- |
| [`nishanthturnstile/akasha-project`](https://github.com/nishanthturnstile/akasha-project) | The most complete client found: in-memory token sessions, refresh, retry, STAC pagination, and ingestion orchestration | No root `LICENSE` or `LICENSE.md` was present at review time | Use architectural lessons only; do not copy code. Its NISAR GCOV identifier was independently confirmed in the official API specification. |
| [`aashwindev/cognitive-eval-sandbox`](https://github.com/aashwindev/cognitive-eval-sandbox/blob/main/geo/bhoonidhi_stac.py) | A small Python STAC-shaped search wrapper and offline response | MIT | Do not reuse the request path: it targets `/stac/search`, while the current official endpoint is `/data/search`. |
| [`TheFireside/bhoonidhi-proxy`](https://github.com/TheFireside/bhoonidhi-proxy) | A mock Express service for authentication, collection, search, and download response shapes | MIT | Useful for understanding mock-server boundaries, but its README says most endpoints remain unimplemented; it is not a source of live data. |
| [`Digital-India-Hackathon-2026/scriptsquad`](https://github.com/Digital-India-Hackathon-2026/scriptsquad/blob/main/backend/src/bhoonidhi.ts) | Environment-based authentication and an application integration example | No root `LICENSE` was present at review time | Do not copy code. Its search and download paths differ from the current official specification. |

## Adopted patterns

The project independently implements these common, protocol-level patterns against the official documentation:

- one access-token session per run rather than authenticating for every request;
- refresh before expiry using `userId`, `refresh_token`, and `grant_type`;
- bounded retry for HTTP 429 and transient server errors;
- STAC `rel=next` pagination with rate spacing;
- fake HTTP responses in tests so credentials and live API traffic are never required by CI.

It adds a stricter boundary not consistently present in the reviewed clients: a pagination link must stay on the official HTTPS API origin before the bearer token is sent.

No upstream source code was copied into `india-sar-stack`; the implementation is based on the official API contract and covered by project-authored tests.
