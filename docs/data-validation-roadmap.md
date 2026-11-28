# Data validation cycles — Rio Integra
Scope: data only. SMTR, Prefeitura do Rio de Janeiro, challenge historical files with verified SHA-256. No hidden case dates or labels queried. Never treat observation absence as missed trip. 
D01 GPS quality across all three historical Saturdays: ID joins, clock anomalies, duplicates, per-minute evidence, providers and mode coverage.
D02 Arrival reliability: observed gaps, threshold sensitivity, eligibility and recurring exact groups.
D03 Out-of-day historical reference: leave one Saturday out; report reference availability and deviations, not accuracy.
D04 Planned frequency: exact shape/stop/sequence/service, Saturday calendar, shifted time bands, count ambiguity and exclusions. No official contract compliance.
D05 Replay causality: future work reconstruct crossings with both event and receipt cutoff and measure detection latency. No availability timestamp in arrivals CSV.
D06 Independent geometry ground truth and robustness: holdout trajectories, artificial dropout, clock shifts, duplicate injection.
D07 Live stability: bounded explicit minute probes, source status and cross-feed coverage; do not compare anonymized cases to live.
D08 Commercial decision gates: supported vs unsupported metrics with denominators. 
First five matrix jobs run D01–D04. Keep artifacts and report results by day, not pooled confidence. No frontend changes.