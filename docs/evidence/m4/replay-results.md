# M4 streaming and CDC replay evidence

**Historical run:** 2026-12-15, Build Log Session 11.

| Test | Recorded result |
| --- | --- |
| Kafka topic setup | Eight Atlas topics created/reproducible |
| Debezium CDC | Connector running for phase_execution, daily_report, npt_event and work_orders |
| Campaign C01 replay | 8 campaign P90 alerts |
| Campaign NPT replay | 113 campaign NPT alerts |
| Replay cleanup | Zero temporary report/NPT rows remained |
| 3W labelled hydrate event | Alert raised before labelled minute ended |
| 3W detection lead time | 0.35 minutes |
| C-MAPSS engine replay | 16 predicted remaining cycles warning |
| Malformed sensor message | Routed to atlas.dlq; stream continued |

The replay commands and behaviour are documented in `streaming/README.md`. Alert counts and timing are from Session 11 of the build log. These results are not represented as a fresh replay on 2026-12-28.
