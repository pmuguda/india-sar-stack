# Data access and licensing policy

Last reviewed: **2026-07-18**

This document separates the license of `india-sar-stack` from the terms governing upstream satellite products. It is an engineering policy, not legal advice. The Bhoonidhi classifications below are based on the official EULA and FAQ as displayed on **2026-07-18**; the EULA states that NRSC/ISRO may change its terms without notice.

## Repository license boundary

| Material | Repository treatment |
| --- | --- |
| Original source code | MIT License |
| Original documentation and schemas | MIT License |
| Project-authored synthetic demo records | MIT License; explicitly fictional and not provider metadata |
| Satellite imagery and derived provider products | Not included in the MIT grant |
| Upstream catalog metadata | Cache only the minimum normalized fields allowed by the collection-specific policy below |
| Provider thumbnails and browse images | Link remotely by default; do not mirror without documented permission |
| Mission/provider names | Used descriptively; no affiliation or endorsement implied |
| Provider logos | Do not include without explicit permission |

**Free access is not the same as an open redistribution license.** A product being searchable or downloadable without payment does not automatically permit this repository to republish the file, thumbnail, or complete metadata record.

## Initial source register

| Mission/product family | Official access route under consideration | Discovery status | Redistribution position in this repository |
| --- | --- | --- | --- |
| EOS-04 / RISAT-1A MRS and CRS | Bhoonidhi authenticated STAC API | Listed as free/open for registered users | Normalized metadata may be published with `ISRO-IRS` attribution; original imagery is not mirrored by project policy |
| EOS-04 / RISAT-1A FRS1 and FRS2 | Bhoonidhi authenticated STAC API | Listed as priced for non-government users | Official links only; do not cache or redistribute the original product |
| RISAT-1 SAR | Bhoonidhi or another official NRSC archive when exposed | Planned, availability-dependent | No imagery mirroring; do not imply complete archive coverage |
| RISAT-2 series | Official public source, if one exists for a product | Restricted/unknown by default | Do not ingest assets; index public metadata only after source and terms review |
| NISAR S-band | Bhoonidhi / official ISRO distribution | Daily processed products released from 2026-07-08; API currently lists beta RSLC, GSLC, and GCOV collections | Local normalized metadata and remote official links only until joint-mission/provider redistribution terms are explicit |
| NISAR L-band | NASA Earthdata / ASF, only if the joint-mission scope is approved | Optional Phase 4 | Preserve NASA/ASF license and attribution fields; do not relicense |

## Bhoonidhi EULA engineering interpretation

The current official [Bhoonidhi EULA](https://bhoonidhi.nrsc.gov.in/bhoonidhi/htmls/TnC.html) permits registered users to develop lawful commercial and non-commercial applications. For qualifying free/open ISRO data it grants worldwide, royalty-free rights to publish, reproduce, distribute, communicate publicly, and combine the data, subject to `ISRO-IRS` attribution.

That permission has important boundaries:

- access still requires a registered user and may require API/IP enablement;
- the original data may not be redistributed commercially or commercialized in its original form;
- products finer than 5 m may be priced for non-government users;
- non-IRS collections remain subject to the respective source provider's additional terms;
- the terms can change immediately when NRSC/ISRO posts a revision;
- warranty, liability, indemnification, and product-quality disclaimer provisions remain applicable.

The official [Bhoonidhi FAQ](https://bhoonidhi.nrsc.gov.in/bhoonidhi/htmls/FAQ2.html) specifically lists EOS-04 CRS and MRS as free/open and EOS-04 FRS1 and FRS2 as priced for non-government users. Therefore the connector classifies collections rather than treating all EOS-04 records alike.

This repository still chooses not to mirror imagery. For free/open EOS-04 MRS/CRS records, `permitted` means the minimum normalized discovery metadata can be published with attribution under the reviewed EULA. For priced FRS records, `link-only` means the app may show an official hyperlink but must not copy the product. For NISAR, `unknown` remains appropriate because it is a NASA-ISRO joint mission and no product-specific redistribution statement was found in the reviewed release material.

See [`docs/legal/bhoonidhi-eula-review.md`](docs/legal/bhoonidhi-eula-review.md) for the decision record.

## Connector review requirements

The source register is intentionally conservative. A connector cannot move from `planned` to publicly `enabled` until a pull request records:

1. the official endpoint and owner;
2. authentication and rate-limit behavior;
3. the exact source terms or policy URL and review date;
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
- Every Bhoonidhi-derived item must carry the reviewed terms URL and review date.
- EOS-04 items covered by the free/open grant must carry `ISRO-IRS` attribution.
- NISAR items must additionally remain labeled as NASA-ISRO joint-mission data.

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

## Terms-change response

Because Bhoonidhi can change the EULA without notice, a public deployment must periodically recheck the official terms. If the reviewed text changes, downgrade affected collection records to `unknown` or `link-only`, stop publishing newly ingested metadata, and review the change before resuming.

## Takedown and correction

If a provider reports an incorrect attribution, stale access classification, or impermissible cached artifact, disable the affected connector or asset immediately, preserve the report, and correct the source register before re-enabling it.
