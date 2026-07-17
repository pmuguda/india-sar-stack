# Bhoonidhi connector

The first provider connector targets the official Bhoonidhi STAC search API. It runs outside the browser so that a user's password and bearer token never enter client-side JavaScript.

## Confirmed interface

- Authentication: `POST https://bhoonidhi-api.nrsc.gov.in/auth/token`
- Refresh: `POST https://bhoonidhi-api.nrsc.gov.in/auth/token` with `userId`, `refresh_token`, and `grant_type=refresh_token`
- Collections: `GET https://bhoonidhi-api.nrsc.gov.in/data/collections`
- Search: `POST https://bhoonidhi-api.nrsc.gov.in/data/search`
- Search response: STAC `FeatureCollection`
- Maximum search page size: 500 items; subsequent pages use the response's `rel=next` link
- Authentication rate limit: 20 requests per hour per IP
- Search rate limit: 3 requests per second per IP
- Network prerequisite: Bhoonidhi must whitelist the caller's static public IPv4 address

The authoritative specification is the [Bhoonidhi API documentation](https://bhoonidhi.nrsc.gov.in/bhoonidhi-api/). Contact instructions for API enablement are published there.

The live collection registry presently confirms these NISAR S-SAR beta collections:

- `NISAR_SSAR-Beta_RSLC`
- `NISAR_SSAR-Beta_GSLC`
- `NISAR_SSAR-Beta_GCOV`

## Local metadata pull

After Bhoonidhi has enabled API access for your IP, place credentials in the process environment—not in a file committed to the repository:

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
  --limit 100 \
  --all-pages
```

The search writes `data/local-catalog.json` with user-only file permissions. Git ignores this file. To inspect the exact request without credentials or an API call, append `--dry-run`. Raw provider output is available only through the explicit `--raw` flag and standard output; the command will not save it to a repository file.

Serve the repository and opt into the private local catalog:

```text
http://localhost:8767/?catalog=local
```

Without that query parameter, the app continues to load the fictional demonstration catalog.

## Safety and normalization

- Access and refresh tokens live only in process memory.
- Expiring access tokens are refreshed with the official payload, including `userId`.
- HTTP 429 and transient 5xx responses use bounded backoff.
- Pagination is rate-spaced and restricted to HTTPS links on `bhoonidhi-api.nrsc.gov.in`; a provider response cannot redirect the bearer token to another host.
- Only EOS-04 SAR and NISAR S-SAR collections enter normalization.
- Provider assets, arbitrary links, and unknown properties are removed.
- The normalized item links back to its official Bhoonidhi item endpoint.
- Provider polarization codes such as `DH` are retained but are not guessed into channel lists until an official, tested mapping is added.
- EOS-04 MRS/CRS records are classified as registered-user free/open and carry the required `ISRO-IRS` attribution.
- EOS-04 FRS1/FRS2 records are classified as priced and link-only for this project.
- NISAR remains `unknown` for redistribution because joint-mission/provider terms need explicit confirmation.
- Every normalized record carries the official terms URL and the date on which it was reviewed.

No imagery is downloaded by this command.

## GitHub Actions smoke pull

`.github/workflows/bhoonidhi-ingest.yml` provides a manual metadata-only pull using repository secrets named `BHOONIDHI_USER_ID` and `BHOONIDHI_PASSWORD`. It accepts only EOS-04 MRS/CRS collections, strips provider assets through the normalizer, validates `ISRO-IRS` attribution, and retains the normalized catalog as a seven-day workflow artifact. It never commits the catalog.

The feature branch also performs one smoke pull when the workflow file is first pushed. The default query is EOS-04 MRS L2A for the Bengaluru-region bounding box over the previous 30 days.

Ordinary GitHub-hosted runners do not provide a stable egress address. If NRSC rejects the smoke pull because the runner IP is not allowlisted, use a self-hosted Linux runner with static egress and the label `bhoonidhi`, ask NRSC to whitelist that address, then select `self-hosted` when manually dispatching the workflow. A GitHub larger runner with static networking can serve the same role if the repository's plan supports it.

Workflow artifacts inherit repository access. Since this repository may be public, the Actions workflow deliberately excludes NISAR and priced FRS collections until their public-redistribution position is resolved.

## Enablement gates

Before search results can feed the public browser, the connector still needs:

1. a live response validation run from an NRSC-whitelisted IP, with no response committed;
2. explicit NISAR S-band product/provider redistribution terms;
3. official mapping of provider polarization codes and any non-standard orbit fields;
4. a server-side deployment with a stable egress IP;
5. an end-user authentication model before any public browser connection.

Until those gates are satisfied, public/static deployments must load only `data/demo-catalog.json`. `data/local-catalog.json` is for the authenticated user's machine and is excluded from Git.
