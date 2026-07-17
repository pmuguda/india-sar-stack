# Bhoonidhi EULA decision record

Reviewed **2026-07-18** against the official [Bhoonidhi Terms and Conditions](https://bhoonidhi.nrsc.gov.in/bhoonidhi/htmls/TnC.html), [registration EULA](https://bhoonidhi.nrsc.gov.in/bhoonidhi/registration.html), and [FAQ](https://bhoonidhi.nrsc.gov.in/bhoonidhi/htmls/FAQ2.html).

This is an engineering interpretation for `india-sar-stack`, not legal advice.

## Relevant permissions

The EULA allows registered users to build lawful offline and online content, services, and applications for commercial and non-commercial purposes. For free/open ISRO remote-sensing data, it grants worldwide, royalty-free rights covering publication, reproduction, distribution, public communication, and combination with other information.

Required attribution: **`ISRO-IRS`**.

Hyperlinking to Bhoonidhi applications does not require permission unless a page states otherwise. NRSC/ISRO invites users to inform `bhoonidhi@nrsc.gov.in` about such use.

## Restrictions and uncertainty

- Original data must not be redistributed commercially or commercialized in its original form.
- Access requires registration; API access separately requires NRSC enablement.
- The free/open category applies to ISRO products at 5 m or coarser. The FAQ separately identifies product families as open or priced.
- Products finer than 5 m are priced for non-government entities, subject to the stated exceptions and government-entity process.
- Non-IRS collections also carry their original provider's terms.
- The EULA may change without notice and continued use accepts the revised terms.
- The EULA contains warranty disclaimers, liability limits, indemnification obligations, and a specified dispute process.

## Collection decisions

| Collection family | Access | Normalized metadata policy | Reason |
| --- | --- | --- | --- |
| `EOS-04_SAR-MRS_*` | Registered free/open | `permitted`, with `ISRO-IRS` | FAQ identifies EOS-04 MRS as free/open; EULA grants publication/distribution rights for qualifying free/open ISRO data |
| `EOS-04_SAR-CRS_*` | Registered free/open | `permitted`, with `ISRO-IRS` | FAQ identifies EOS-04 CRS as free/open |
| `EOS-04_SAR-FRS1_*` | Priced for NGE | `link-only` | FAQ identifies EOS-04 FRS1 as priced; the repository does not infer redistribution permission |
| `EOS-04_SAR-FRS2_*` | Priced for NGE | `link-only` | FAQ identifies EOS-04 FRS2 as priced; the repository does not infer redistribution permission |
| `NISAR_SSAR-*` | Registered Bhoonidhi access | `unknown`; local normalization and official links only | NISAR is a NASA-ISRO joint mission and the reviewed release page does not state a product-specific redistribution licence |

These values govern normalized discovery metadata. The project does not mirror original imagery under any row, even where the EULA might allow non-commercial redistribution.

## Operational controls

1. Store the official terms URL and `terms_reviewed_at` on normalized records.
2. Show provider attribution in record details.
3. Keep provider assets out of normalized catalog output.
4. Recheck terms before enabling a public cached catalog and periodically thereafter.
5. If terms change, downgrade affected records to `unknown` or `link-only` pending review.
6. Ask NRSC/ISRO for written clarification before treating NISAR metadata or assets as publicly redistributable.
