# Architecture

## Principles

1. **Discovery before download.** The first responsibility is to make official records searchable and understandable.
2. **Provider remains authoritative.** Assets stay with the official provider unless explicit terms allow otherwise.
3. **Authentication stays server-side.** Browser code never stores provider passwords or refresh tokens.
4. **Access and license are different fields.** Free download does not prove redistribution permission.
5. **Candidate means candidate.** A scene group is not declared InSAR-ready without sufficient compatibility metadata.
6. **Partial upstream failure is normal.** One unavailable portal must not erase healthy-source results.

## Proposed components

```text
┌────────────────────────────────────────────────────────────┐
│ Browser console                                            │
│ AOI · mission filters · timeline · candidate stack · export│
└────────────────────────────┬───────────────────────────────┘
                             │ normalized STAC search
┌────────────────────────────▼───────────────────────────────┐
│ Aggregation boundary                                       │
│ source health · auth sessions · field mapping · pagination │
└──────────────┬──────────────────────────┬──────────────────┘
               │                          │
┌──────────────▼─────────────┐  ┌────────▼──────────────────┐
│ Bhoonidhi connector         │  │ Optional joint NISAR     │
│ EOS-04 · RISAT · NISAR-S    │  │ official NASA/ASF source│
└─────────────────────────────┘  └───────────────────────────┘
```

## Frontend

The Phase 1 prototype keeps the same low-dependency approach as `open-sar-triad`: static HTML, CSS, JavaScript, and Leaflet. It loads a small synthetic STAC-like catalog, applies filters and AOI intersection in the browser, and groups compatible candidate stacks. This makes the design portable to GitHub Pages and keeps the interface easy to inspect.

Once catalog volume exceeds what a partitioned static index can support, the frontend should query a STAC API rather than load one global GeoJSON file into memory.

## Connector boundary

Each connector should implement the following logical operations:

```text
health()                    -> source capability/status
collections()               -> normalized SAR collections
search(query, page_token)   -> normalized STAC Item page
resolve_access(item, user)  -> official download/open-portal action
```

`connectors/bhoonidhi.py` is the first executable boundary. It implements in-memory authentication and catalog search, but intentionally does not normalize, cache, or download provider records yet. Bhoonidhi requires a static public IPv4 allowlist, so a production deployment needs stable server-side egress rather than a direct browser request.

The normalized response must retain:

- official source URL;
- upstream item/record identifier;
- source portal;
- collection and product type;
- acquisition geometry and datetime;
- SAR, satellite, projection, and viewing properties where present;
- access and redistribution classifications;
- raw-field provenance for every nontrivial mapping.

## Candidate stack engine

The first grouping pass should require compatible values where known:

- mission/platform;
- instrument and frequency band;
- track or relative orbit;
- frame/burst identifier when applicable;
- instrument mode;
- processing level and product type;
- polarization set;
- orbit direction;
- adequate AOI overlap.

It should then calculate temporal baselines and report missing fields. Perpendicular baselines require compatible orbit/position metadata and must remain unavailable rather than guessed when that metadata is absent.

## Storage

The preferred order is:

1. live provider query with short-lived response caching;
2. project-generated normalized metadata cache when terms permit;
3. no asset mirroring by default.

If a large cache becomes necessary, use pgSTAC/PostGIS for search and PMTiles or partitioned GeoParquet for low-zoom footprint visualization. Do not commit bulk provider metadata to Git.

## Security

- Use short-lived server-side sessions for provider tokens.
- Encrypt persisted secrets when persistence is unavoidable.
- Redact authorization headers, cookies, signed query parameters, and credentials from logs.
- Apply strict allowlists to asset URL schemes and hostnames.
- Treat all upstream text and URLs as untrusted input.
- Export scripts with defensive quoting and no embedded secrets.
