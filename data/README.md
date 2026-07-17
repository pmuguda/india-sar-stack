# Local data directory

This repository does not distribute satellite imagery or mirrored provider catalogs.

Locally downloaded data files are ignored by Git. Keep provider credentials, signed URLs, order manifests, and personally identifiable account information outside this directory as well.

`python3 -m connectors.bhoonidhi search ...` creates `local-catalog.json` here. It contains a stripped, normalized view of records returned to the current user, uses private file permissions, and remains ignored. Open the app with `?catalog=local` to view it on the same machine. Do not force-add it to Git: EOS-04 permissions vary by collection, NISAR redistribution remains unresolved, and every public catalog needs attribution plus a current terms review.

Committed files in this directory are limited to:

- `demo-catalog.json` — fictional project-authored STAC-like records used to exercise the interface;
- `sources.json` — project-authored connector capability and review metadata;
- this policy file.

Every demo feature must use a `DEMO-` identifier, set `india_sar:synthetic` to `true`, use `synthetic-demo` as its source portal, and contain no assets. Automated tests enforce these constraints.
