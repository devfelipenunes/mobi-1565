# API discovery

18 read-only probes. Install `python -m pip install -r requirements-research.txt`, then run `python -m unittest discover -s tests -v` and `python research/probe.py`. Filter via `--only its.bus gbfs.status`.

The JSON report records HTTP status, response size, content type, elapsed time and aggregate schema evidence. No raw payloads or vehicle identifiers are saved. GTFS ZIP checks required filenames (not full feed validity); GTFS-RT decodes protobuf. Empty is distinct from invalid, HTTP errors, transport failures and size limits. No authentication or hidden challenge dates. Maximum 32 MiB per response, sequential calls spaced by at least 350 ms. Single-run latency is not SLA; external outcomes are informational, unit tests are the deterministic gate. A successful response does not establish commercial licensing.
