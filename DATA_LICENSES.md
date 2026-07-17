# Data access and licensing policy

Last reviewed: **2026-07-18**

This document separates the license of `india-sar-stack` from the terms governing upstream satellite products. It is an engineering policy, not legal advice.

## Repository license boundary

| Material | Repository treatment |
| --- | --- |
| Original source code | MIT License |
| Original documentation and schemas | MIT License |
| Project-authored synthetic demo records | MIT License; explicitly fictional and not provider metadata |
| Satellite imagery and derived provider products | Not included in the MIT grant |
| Upstream catalog metadata | Not assumed redistributable; normalize or cache only when provider terms permit |
| Provider thumbnails and browse images | Link remotely by default; do not mirror without documented permission |
| Mission/provider names | Used descriptively; no affiliation or endorsement implied |
| Provider logos | Do not include without explicit permission |

**Free access is not the same as an open redistribution license.** A product being searchable or downloadable without payment does not automatically permit this repository to republish the file, thumbnail, or complete metadata record.

## Initial source register

| Mission/product family | Official access route under consideration | Discovery status | Redistribution position in this repository |
| --- | --- | --- | --- |
| EOS-04 / RISAT-1A SAR | Bhoonidhi authenticated STAC API | Search interface confirmed; server-side prototype implemented | Store project-generated normalized fields and official links only until terms are documented |
| RISAT-1 SAR | Bhoonidhi or another official NRSC archive when exposed | Planned, availability-dependent | No imagery mirroring; do not imply complete archive coverage |
| RISAT-2 series | Official public source, if one exists for a product | Restricted/unknown by default | Do not ingest assets; index public metadata only after source and terms review |
| NISAR S-band | Bhoonidhi / official ISRO distribution | Daily processed products released from 2026-07-08; API collection IDs pending verification | Remote official links; provider terms control every asset |
| NISAR L-band | NASA Earthdata / ASF, only if the joint-mission scope is approved | Optional Phase 4 | Preserve NASA/ASF license and attribution fields; do not relicense |

The source register is intentionally conservative. A connector cannot move from `planned` to `enabled` until a pull request records:

1. the official endpoint and owner;
2. authentication and rate-limit behavior;
3. the exact source terms or policy URL;
4. whether metadata caching is allowed;
5. whether thumbnails may be proxied or cached;
6. whether direct asset URLs may be exposed;
7. required attribution;
8. a removal/contact procedure.

The machine-readable companion to this table is [`data/sources.json`](data/sources.json). The official [Bhoonidhi API specification](https://bhoonidhi.nrsc.gov.in/bhoonidhi-api/) and [NISAR S-band release page](https://bhoonidhi.nrsc.gov.in/NISAR/NisarProducts.html) are the current primary sources. Neither page is treated as permission to relicense or mirror its records.

## Catalog representation

- Aggregated STAC Collections should use `license: "various"` when products have different or unresolved terms.
- An upstream SPDX license may be copied only when the official source explicitly declares it.
- Unknown redistribution rights must remain `unknown`; they must never be silently converted to MIT, CC0, or CC BY.
- Access status is recorded separately from copyright/license status.
- Every Item must retain a canonical link to its official source record.

Proposed access values:

- `open-direct`
- `free-account`
- `priced`
- `restricted`
- `unknown`

Proposed redistribution values:

- `permitted`
- `metadata-only`
- `link-only`
- `restricted`
- `unknown`

## Credentials and user data

- Never commit credentials, refresh tokens, cookies, downloaded order manifests, or signed URLs.
- Never ask users to place passwords in shareable URLs or generated notebooks.
- Prefer per-user provider authentication over a shared scraping account.
- Redact tokens and signed query strings from logs.
- Downloaded assets remain outside this repository and should be ignored by Git.

## Takedown and correction

If a provider reports an incorrect attribution, stale access classification, or impermissible cached artifact, disable the affected connector or asset immediately, preserve the report, and correct the source register before re-enabling it.
