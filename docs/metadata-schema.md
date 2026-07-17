# SAR metadata profile

`india-sar-stack` normalizes source records toward STAC Items rather than inventing a separate catalog format.

## Standard extensions

Use established STAC extensions whenever the source provides sufficient information:

- SAR Extension for frequency band, polarizations, product type, observation direction, instrument mode, resolution, and pixel spacing;
- Satellite Extension for orbit state and relative/absolute orbit;
- Projection Extension for CRS, shape, and transform;
- View Extension for incidence and off-nadir angles.

The current validation contract is in [`schemas/sar-scene.schema.json`](../schemas/sar-scene.schema.json). It validates the normalized fields required by the UI without claiming to replace the upstream STAC schemas.

## Project fields

The `india_sar` namespace is local to this project until/unless it is published as a formal STAC extension.

| Field | Meaning |
| --- | --- |
| `india_sar:source_portal` | Canonical portal identifier, initially `bhoonidhi` or an approved joint-mission source |
| `india_sar:source_record_url` | Canonical official record or search-result URL |
| `india_sar:access_status` | `open-direct`, `free-account`, `priced`, `restricted`, or `unknown` |
| `india_sar:redistribution_status` | `permitted`, `metadata-only`, `link-only`, `restricted`, or `unknown` |
| `india_sar:attribution` | Provider-required credit text, such as `ISRO-IRS` |
| `india_sar:terms_url` | Official terms used for the classification |
| `india_sar:terms_reviewed_at` | Date on which the project reviewed those terms |
| `india_sar:license_basis` | Machine-readable project decision identifier; not an SPDX licence |
| `india_sar:joint_mission` | Whether the mission must be labeled as a partnership rather than exclusively Indian |
| `india_sar:synthetic` | Whether the record is a fictional project-authored demo rather than a provider acquisition |
| `india_sar:stack_fields_missing` | Compatibility fields absent from the source record |

## Minimum discovery fields

Every normalized scene should contain:

- stable source-derived `id`;
- `collection`;
- acquisition `datetime`;
- valid geometry and bounding box;
- platform and instrument;
- official source record URL;
- access status;
- redistribution status.

Unknown values must remain unknown. Do not manufacture orbit, polarization, mode, resolution, or license values from filenames unless the mapping is documented and tested.

Access and redistribution are collection-dependent. The current Bhoonidhi policy mapping is documented in [`docs/legal/bhoonidhi-eula-review.md`](legal/bhoonidhi-eula-review.md). `permitted` on a normalized EOS-04 MRS/CRS record does not relicense the provider data as MIT and does not authorize this project to sell the original imagery.

## Candidate stack grouping

A stack candidate should include a machine-readable compatibility report:

```json
{
  "compatible": false,
  "blocking_mismatches": ["sar:polarizations"],
  "missing_fields": ["sat:relative_orbit"],
  "warnings": ["Perpendicular baseline cannot be computed"]
}
```

The report is project-generated metadata and may be licensed with the project code, but the source records used to derive it retain their provider terms.

The prototype groups only records with matching collection, platform, frequency band, polarization set, instrument mode, product type, orbit direction, and relative orbit. Every group must also share a non-empty common bounding-box intersection. This is deliberately conservative and still does not prove interferometric compatibility.
