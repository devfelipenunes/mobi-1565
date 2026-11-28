# Data evidence — 28 November 2026
Source: SMTR, Prefeitura do Rio de Janeiro, public challenge archives; SHA-256 checks against manifest. Three 90-minute Saturdays, not whole days. No hidden evaluation data.

## D01–D05
CI: https://github.com/devfelipenunes/mobi-1565/actions/runs/46161236961.
3,581,120 GPS rows; 2,793,518 shape matches (78.0%); 587,344 trip matches (16.4%); 148,514 duplicate vehicle/timestamp; 654,223 out of receipt order after deduplication; 53,438 older than 2m at receipt-minute start; 27,332 older than 5m; 1,241 future beyond receipt minute. GPS counts per day 1,200,542 / 1,156,191 / 1,224,387. Distinct vehicles 4,094 / 4,083 / 4,102. All 90 minute buckets present per day. Not fleet completeness.
222,870 arrival records and 123,111 eligible intervals. 6,229 exact groups eligible on all 3 days; 3,340 had at least one interval >20 min each day (53.6%). This threshold is descriptive, not a violation.
Nominal Saturday GTFS frequency band comparison: 102,387/123,111 eligible intervals matched (83.2%), 4,274 >2x band, 36,988 <0.5x band. Calendar date exceptions and overlapping combined service not resolved.
Leave-one-day-out: 100,155/123,111 matched historical reference (81.4%), 8,003 >20min and >2x training median; symmetric offline validation can include later days, not a prospective causal baseline.

## D06 five example lines
Proximity CI https://github.com/devfelipenunes/mobi-1565/actions/runs/46161297046; projected CI https://github.com/devfelipenunes/mobi-1565/actions/runs/46161383810. 4,674 GPS-derived reference passages. Proximity 40m recovered 3,232 (69.1%), match rate 3,232/5,875 (55.0%). Projection:
| Watermark | Matched | Reference recovery | Output match | Range of per-line p95 availability delay |
| --- | ---: | ---: | ---: | --- |
| 0s | 4652 | 99.5% | 94.7% | 73–79s |
| 30s | 4655 | 99.6% | 96.4% | 98–100s |
| 60s | 4655 | 99.6% | 96.7% | 127–131s |
| 120s | 4656 | 99.6% | 97.1% | 188–192s |
Drop every fifth minute at 60s: 4,498/4,674 recovered (96.2%); synthetic +3h shift every seventh minute: 4,533/4,674 (97.0%); duplicate injection invariant. Reference and algorithm share GPS and similar projection: agreement, not independent real-world precision. Availability is passage-estimate availability, not alert latency. 30s is candidate tradeoff to test network-wide, not proven optimum.
