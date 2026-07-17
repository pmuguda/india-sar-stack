# india-sar-stack

**An unofficial, map-first discovery and candidate stack-planning console for publicly accessible SAR data and metadata from Indian-operated and ISRO-partnered missions.**

> [!IMPORTANT]
> This project is not affiliated with, endorsed by, or operated by ISRO, NRSC, NASA, JPL, ASF, or any data provider. The MIT license applies to this repository's original code and documentation only. Satellite data, metadata, previews, names, and marks remain governed by their respective providers. See [DATA_LICENSES.md](DATA_LICENSES.md).

## Status

`india-sar-stack` is in **Phase 0: contract and interface scaffold**. The repository currently provides:

- a working browser UI shell in the `open-sar-triad` design family;
- an India-focused SAR mission scope;
- AOI drawing and initial SAR filter controls;
- a normalized STAC-oriented scene metadata profile;
- a license and access decision framework;
- automated repository contract checks.

The UI intentionally does not query or redistribute provider data yet. Live catalog connectors will be added only after their authentication, rate-limit, attribution, and redistribution requirements are documented.

## Mission scope

The initial scope is deliberately narrow:

| Mission | SAR system | Initial treatment |
| --- | --- | --- |
| EOS-04 / RISAT-1A | C-band SAR | Primary Bhoonidhi connector target |
| RISAT-1 | C-band SAR | Historical catalog target where officially exposed |
| RISAT-2 series | X-band SAR | Metadata only when an official public source permits it; no availability assumption |
| NISAR | L- and S-band SAR; NASA-ISRO joint mission | S-band via Indian distribution first; joint-mission labeling everywhere |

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

The current interface is an honest scaffold: it provides the visual system and AOI interaction while marking all upstream connectors as unconfigured.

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
├── css/style.css
├── data/README.md
├── docs/
│   ├── architecture.md
│   └── metadata-schema.md
├── js/app.js
├── schemas/sar-scene.schema.json
├── tests/test_contract.py
├── CONTRIBUTING.md
├── DATA_LICENSES.md
├── LICENSE
├── NOTICE.md
└── index.html
```

## Roadmap

- **Phase 0 — foundation:** UI shell, scope, license policy, metadata contract.
- **Phase 1 — Bhoonidhi discovery:** authenticated STAC search for confirmed SAR collections; footprints and metadata only.
- **Phase 2 — candidate stacks:** compatibility grouping, temporal network, manifest export.
- **Phase 3 — previews:** provider browse assets or permitted range-read previews; never silently mirror imagery.
- **Phase 4 — joint NISAR view:** optional L-/S-band discovery across authorized official sources.

## License

Original repository code and documentation are licensed under the [MIT License](LICENSE).

That license does **not** grant rights to satellite imagery, upstream metadata, remote assets, provider names, mission marks, or logos. See [DATA_LICENSES.md](DATA_LICENSES.md) and [NOTICE.md](NOTICE.md).
