# Bhoonidhi connector

The first provider connector targets the official Bhoonidhi STAC search API. It runs outside the browser so that a user's password and bearer token never enter client-side JavaScript.

## Confirmed interface

- Authentication: `POST https://bhoonidhi-api.nrsc.gov.in/auth/token`
- Search: `POST https://bhoonidhi-api.nrsc.gov.in/data/search`
- Search response: STAC `FeatureCollection`
- Maximum search size: 500 items
- Authentication rate limit: 20 requests per hour per IP
- Search rate limit: 3 requests per second per IP
- Network prerequisite: Bhoonidhi must whitelist the caller's static public IPv4 address

The authoritative specification is the [Bhoonidhi API documentation](https://bhoonidhi.nrsc.gov.in/bhoonidhi-api/). Contact instructions for API enablement are published there.

## Local search prototype

After Bhoonidhi has enabled API access for your IP, place credentials in the process environment—not in a file committed to the repository:

```bash
export BHOONIDHI_USER_ID="your-user-id"
export BHOONIDHI_PASSWORD="your-password"

python3 -m connectors.bhoonidhi \
  --collection EOS-04_SAR-MRS_L2A \
  --bbox 76.0 12.0 79.0 15.0 \
  --datetime 2025-01-01T00:00:00Z/2025-12-31T23:59:59Z \
  --online-only \
  --limit 100
```

The prototype authenticates once, keeps the access token only in process memory, and writes the raw search response to standard output. It does not download assets.

## Enablement gates

Before search results can feed the public browser, the connector still needs:

1. a captured sample response with secrets and signed URLs removed;
2. an explicit property-to-STAC normalization map;
3. confirmation of which normalized metadata fields may be cached or republished;
4. verified NISAR S-band API collection identifiers;
5. backoff behavior for HTTP 429 and safe token refresh;
6. a server-side deployment with a stable egress IP.

Until those gates are satisfied, the browser loads only `data/demo-catalog.json`, whose records are fictional and clearly marked synthetic.
