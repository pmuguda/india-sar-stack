# india-sar-stack

**An unofficial, map-first discovery and candidate stack-planning console for publicly accessible SAR data and metadata from Indian-operated and ISRO-partnered missions.**

> [!IMPORTANT]
> This project is not affiliated with, endorsed by, or operated by ISRO, NRSC, NASA, JPL, ASF, or any data provider. The MIT license applies to this repository's original code and documentation only. Satellite data, metadata, previews, names, and marks remain governed by their respective providers. See [DATA_LICENSES.md](DATA_LICENSES.md).

## Status

`india-sar-stack` is in **Phase 1: functional discovery prototype**. The repository currently provides:

- a working browser in the `open-sar-triad` design family;
- an India-focused SAR mission scope;
- synthetic footprints, AOI drawing, and interactive mission/SAR filters;
- explainable candidate-stack grouping by orbit, mode, product, polarization, and common footprint;
- a normalized STAC-oriented scene metadata profile;
- a server-side Bhoonidhi collection discovery, token refresh, paginated search, and normalization client;
- a machine-readable provider source registry;
- a license and access decision framework;
- automated repository contract checks.

The browser loads project-authored synthetic records by default. A developer can explicitly load a private, Git-ignored catalog normalized from their own Bhoonidhi session. The official API is authenticated and requires static-IP whitelisting, so credentials and provider tokens always stay in the server-side command; provider assets and arbitrary links are stripped from local browser output.

## Mission scope

The initial scope is deliberately narrow:

| Mission | SAR system | Initial treatment |
| --- | --- | --- |
| EOS-04 / RISAT-1A | C-band SAR | Primary Bhoonidhi connector target |
| RISAT-1 | C-band SAR | Historical catalog target where officially exposed |
| RISAT-2 series | X-band SAR | Metadata only when an official public source permits it; no availability assumption |
| NISAR | L- and S-band SAR; NASA-ISRO joint mission | Released S-band products via Indian distribution first; joint-mission labeling everywhere |

Non-Indian missions such as Sentinel-1, ALOS PALSAR, SAOCOM, ICEYE, Umbra, and Capella are out of scope. Scatterometers are radar instruments but not imaging SAR, so they are also out of scope.

## Product direction

The project has two connected modes:

1. **Discover** — search acquisitions by AOI, time, mission, frequency band, product level, instrument mode, orbit direction, look direction, polarization, resolution, and access status.
2. **Build a candidate stack** — group acquisitions that appear compatible by mission, track/frame, mode, polarization, product level, and spatial overlap; expose missing metadata; calculate temporal baselines; and export processing manifests.

The word **candidate** matters. The application must not promise InSAR compatibility without sufficient orbit, frame/burst, timing, and processing metadata.

## Interface

Serve the repository locally:

```bash
python3 -m http.server 8767
```

Then open <http://localhost:8767>.

The interface loads nine fictional acquisitions across Bengaluru, Delhi, and Assam. Try **Use Bengaluru demo AOI**, change polarization to `HH`, and inspect the three-scene EOS-04 candidate group. Every demo record is marked synthetic and contains no downloadable asset.

## Bhoonidhi connector

The official [Bhoonidhi API specification](https://bhoonidhi.nrsc.gov.in/bhoonidhi-api/) confirms authenticated STAC collection/search endpoints, a 500-item page limit, rate limits, and a static public IPv4 allowlist requirement. It currently lists EOS-04 SAR plus NISAR S-SAR beta RSLC, GSLC, and GCOV collections. The repository includes a credential-safe Python metadata client:

```bash
export BHOONIDHI_USER_ID="your-user-id"
export BHOONIDHI_PASSWORD="your-password"

python3 -m connectors.bhoonidhi collections

python3 -m connectors.bhoonidhi search \
  --collection EOS-04_SAR-MRS_L2A \
  --bbox 76.0 12.0 79.0 15.0 \
  --datetime 2025-01-01T00:00:00Z/2025-12-31T23:59:59Z \
  --online-only \
  --polarization DH \
  --look right \
  --orbit descending \
  --all-pages
```

The search writes `data/local-catalog.json`, which Git ignores and which contains normalized discovery fields but no upstream assets. Open <http://localhost:8767/?catalog=local> to view it. See [docs/connectors/bhoonidhi.md](docs/connectors/bhoonidhi.md) for prerequisites, safety behavior, and remaining enablement gates. The [Bhoonidhi EULA review](docs/legal/bhoonidhi-eula-review.md) records why EOS-04 MRS/CRS metadata may carry `permitted` with `ISRO-IRS` attribution, while priced FRS products remain link-only and NISAR redistribution remains unresolved.

For repository-managed credentials, the manual **Pull Bhoonidhi SAR metadata** GitHub Actions workflow performs the same normalization and uploads a seven-day catalog artifact. Its artifact path is intentionally limited to free/open EOS-04 MRS/CRS metadata. A static-egress self-hosted runner is recommended because NRSC API access is IP-allowlisted.

## Architecture

```text
Browser discovery console
          |
Normalized STAC search layer
          |
  +-------+----------------+
  |                        |
Bhoonidhi connector   Optional joint-mission connector
(EOS-04, RISAT,       (NISAR products distributed by
 NISAR S-band)         NASA/ASF, subject to scope review)
```

Provider credentials must never be embedded in the browser, committed to Git, written to generated scripts, or logged. Authenticated catalog access will use a narrowly scoped server-side session/proxy when required.

See [docs/architecture.md](docs/architecture.md) and [docs/metadata-schema.md](docs/metadata-schema.md).

## Repository layout

```text
india-sar-stack/
├── .github/workflows/validate.yml
├── connectors/
│   ├── bhoonidhi.py
│   └── normalize.py
├── css/style.css
├── data/
│   ├── demo-catalog.json
│   ├── sources.json
│   └── README.md
├── docs/
│   ├── connectors/bhoonidhi.md
│   ├── research/public-bhoonidhi-clients.md
│   ├── architecture.md
│   └── metadata-schema.md
├── js/
│   ├── app.js
│   └── catalog.js
├── schemas/sar-scene.schema.json
├── tests/test_contract.py
├── CONTRIBUTING.md
├── DATA_LICENSES.md
├── LICENSE
├── NOTICE.md
└── index.html
```

## Roadmap

- **Phase 0 — foundation (complete):** UI shell, scope, license policy, metadata contract.
- **Phase 1 — Bhoonidhi discovery (in progress):** authenticated collection discovery, refresh, pagination, conservative local normalization, and opt-in browser loading are implemented; live-response validation, provider terms, and deployment remain.
- **Phase 2 — candidate stacks:** compatibility grouping, temporal network, manifest export.
- **Phase 3 — previews:** provider browse assets or permitted range-read previews; never silently mirror imagery.
- **Phase 4 — joint NISAR view:** optional L-/S-band discovery across authorized official sources.

## License

Original repository code and documentation are licensed under the [MIT License](LICENSE).

That license does **not** grant rights to satellite imagery, upstream metadata, remote assets, provider names, mission marks, or logos. See [DATA_LICENSES.md](DATA_LICENSES.md) and [NOTICE.md](NOTICE.md).
