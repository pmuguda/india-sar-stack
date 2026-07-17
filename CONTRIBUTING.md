# Contributing

Thank you for helping make Indian SAR data easier to discover responsibly.

## Ground rules

- Keep the project limited to Indian-operated SAR missions and explicitly labeled ISRO-partnered missions.
- Do not add optical missions, scatterometers, or unrelated global SAR providers.
- Never commit credentials, downloaded imagery, signed URLs, cookies, or provider logos.
- Do not describe a dataset as openly licensed without a link to an explicit official license or policy.
- Preserve canonical official source links and attribution fields.
- Describe stack results as **candidate stacks** unless all required compatibility metadata has been verified.

## Connector proposal checklist

A new source connector pull request must include:

1. official endpoint documentation;
2. sample redacted responses;
3. authentication and rate-limit notes;
4. metadata field mapping;
5. data and metadata licensing analysis;
6. error/fallback behavior;
7. tests that run without live credentials.

## Local checks

```bash
python3 -m unittest discover -s tests -v
python3 -m json.tool schemas/sar-scene.schema.json >/dev/null
```

## Commit style

Use concise conventional commits where practical, for example:

- `feat(catalog): add EOS-04 collection mapping`
- `docs(license): document Bhoonidhi metadata terms`
- `fix(stack): reject mixed polarization candidates`
