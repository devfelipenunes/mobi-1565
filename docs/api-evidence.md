# API evidence — discovery, 28 Nov 2026

Evidence from remote read-only requests during the event, before this commit. Response payloads were inspected; successful raw HTTP status was not exposed by the remote tool. Timings are tool-level observations, not SLA. Reproducible runner and CI are a separate PR.

| Source | Observed evidence | Constraint |
|---|---|---|
| [ITS](https://its.mobilidade.rio/docs) | Two bus rows at 13:30 UTC; 4 providers ok; VLT two rows; BRT two current-minute rows, earlier minute empty | Retention varies; shape/trip fields missing for BRT/VLT |
| [ITS OpenAPI](https://its.mobilidade.rio/openapi.json) | v0.2.1b0; position endpoint, health, readiness | 5000 max/page; official challenge recommends <=5 req/s |
| [GTFS-RT bus](https://dados.mobilidade.rio/gtfs/realtime/onibus/vehicle-positions) and [BRT](https://dados.mobilidade.rio/gtfs/realtime/brt/vehicle-positions) | Binary received, not fully decoded in remote tool | Full coverage unverified |
| [GTFS static](https://dados.mobilidade.rio/gtfs/schedule) | Remote extraction size limit | Use official challenge ZIP; binary validation pending |
| [GBFS status](https://riodejaneiro.publicbikesystem.net/customer/gbfs/v3.0/station_status) and [info](https://riodejaneiro.publicbikesystem.net/customer/gbfs/v3.0/station_information) | 402 station rows each, 13:47 UTC snapshot | History, operator vehicle/cost constraints and commercial terms pending |
| [GBFS discovery](https://riodejaneiro.publicbikesystem.net/customer/gbfs/v3.0/gbfs.json) | Eight feeds responded; geofencing/regions empty; pricing currency USD | Do not infer actual fare or restrictions |
| [GIS metro](https://pgeo3.rio.rj.gov.br/arcgis/rest/services/Transporte_Trafego/Transporte_publico/FeatureServer/19) | 2 station records with accessibility and connections | Static facility attributes, not operational elevator status |
| [GIS cycle](https://pgeo3.rio.rj.gov.br/arcgis/rest/services/Transporte_Trafego/Rede_Cicloviaria/MapServer/0) | 495 features | Not necessarily 495 distinct cycleways |
| [GIS BRT](https://pgeo3.rio.rj.gov.br/arcgis/rest/services/Hosted/Trajetos_BRT/FeatureServer/1) | 5 features | Not necessarily 5 active lines |
| [GIS rainfall](https://pgeo3.rio.rj.gov.br/arcgis/rest/services/Geotecnia/Estacoes_AlertaRio/FeatureServer) | 33 features each in layers 0 and 1 | No rainfall readings confirmed |
| [CKAN](https://dadosabertos.rj.gov.br/api/3/action/package_search?q=transporte&rows=1) | 53 catalogue results; 41 resources in five inspected datasets | Metadata, not verified contents |
| [OSRM](https://router.project-osrm.org/) | route returned 6224.7 m, 431.7 s | No live traffic or SLA confirmed |
| Open-Meteo, SMTR predictor | timeout | Inconclusive |
| GTFS trip-updates, service-alerts and VLT vehicle positions | 404 at guessed paths | Not proof no feed exists elsewhere |
| Trânsito Agora | 401 | Authentication needed; no key requested |

Never use APIs to discover original hidden challenge dates or answers. Verify licensing and terms before commercialization. No partner or customer confirmed.
