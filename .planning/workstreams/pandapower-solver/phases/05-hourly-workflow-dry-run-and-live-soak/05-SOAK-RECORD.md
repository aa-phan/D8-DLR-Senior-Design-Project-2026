# Phase 5 soak record: the pandapower hourly job, live

Recorded 2026-11-28 (UTC). pandapower 3.5.6. Counts and words only: no value, hash or run id.

## The window

| | |
|---|---|
| Go-live decided | 2026-11-27 (UTC), by Tejaswini Kalikiri (`pandapower_live_write_decision.md`, Status Accepted) |
| `PANDAPOWER_LIVE` set to `true` | 2026-11-27 08:25 UTC, repository level only (read back by the owner and by the decision maker) |
| First live slot | 2026-11-27 09:00 UTC (the run started at 09:20 UTC) |
| Slot the counted run began at | the first live slot; no restart |
| Restarts of the clock | 0 |
| Red runs since the first live slot | 0 (38 runs, 38 green, read from the GitHub run list at 2026-11-28 22:54 UTC) |
| Fallback slots inside the count | 0 (every city read its own `city_rating`; no static fallback) |

## The passing hourly run

The printed lines of the hourly run started at 2026-11-28 20:20 UTC (read from its Actions log at about 21:13 UTC):

```
gap check: solver psse runs=19 gaps=403
gap check: solver pandapower runs=36 gaps=0
soak: consecutive_slots=35 of 24 fallback_slots=0
soak: pass
```

The same run's study lines were `mode: live`, `outcome: ok` and `rows: run=1 dispatch=4 margin=4 contingency=205`. A scan of its first live log with `scan-log` printed `lines=309 findings=0`.

## The closing check

Run by the owner, about 2026-11-28 22:55 UTC, `soak --since 2026-11-27T09:00:00Z`, exit code 0:

```
gap check: solver psse runs=19 gaps=37
gap check: solver pandapower runs=38 gaps=0
soak: consecutive_slots=37 of 24 fallback_slots=0
soak: pass
```

The `psse` gap lines are the PSS/E laptop job, paused since 2026-11-12; they do not enter the pandapower count (per-solver check). The owner's read-only count of `psse_run` by solver: `pandapower` 38, `psse` 19.

## Sizes

Before the first live write, read by the owner on 2026-11-27 at 05:17 UTC: all four result tables 4,066 rows, 1,744 kB; whole database 22 MB (`05-RETENTION-DECISION.md`). Review limit named by the owner: 250 MB. No size reading was taken at the end of the soak itself. The owner read the sizes after the 01:20 UTC run on 2026-11-29 (counts only):

| Table | Rows | Size |
|---|---|---|
| `psse_run` | 60 | 160 kB |
| `psse_dispatched_capacity` | 240 | 304 kB |
| `psse_voltage_margin` | 240 | 240 kB |
| `psse_contingency_result` | 12,300 | 4,408 kB |
| all four | 12,840 | 5,112 kB (5,234,688 bytes) |

Whole database 26 MB. Growth is about 2.0 MB a day, so the owner's 250 MB limit is about 4 months away.

## Reading

Soak verdict: pass

What the 24 slots prove: pandapower results reached the live database every hour for more than a day, from a runner with no laptop involved, with no private value in the public log (the scanned log had 0 findings) and with the stored rows tagged `pandapower`, shown by the per-solver gap check (0 gaps over 38 runs) and the owner's count by solver. The check counted 37 consecutive slots, above the 24 required.

What they do not prove: agreement with PSS/E. That is AGR-02, recorded in `04-REPLAY-RECORD.md` (19 of 19 recorded runs, with the limits stated there). The soak is also not a check of the Phase 6 view: no dashboard reads pandapower rows until the Phase 6 migration is applied.

The owner's decision after the soak (2026-11-29): leave the job live. The cron-job.org token expires on 2026-12-31 and the owner is letting it lapse on purpose, so the hourly runs stop then; rows already written stay. The owner can also return it to dry runs sooner by deleting the variable (`pandapower_hourly_runbook.md`, section 10); rows already written stay.
