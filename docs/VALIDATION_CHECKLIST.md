# Integration gates

Record UTC, operator alias, versions, test ID, expected and observed evidence, deviations and disposition using [blank templates](../experiments/phase10a/templates.json). All physical checks are pending. Use mock destinations and isolated test stores throughout.

| Step | Procedure | Evidence required |
|---|---|---|
| 1 | Review approvals, inventory, electrical and site controls, backup, hashes and unique port mapping | Sign-off before any interaction and again before board writes |
| 2 | After authorization commission [boards](ESP32_FLASHING_GUIDE.md) individually then use [dry empty-room capture](REAL_CSI_COLLECTION_GUIDE.md) | Stable boots, correct WS1 CRC, bins, link, rates and WE1 ID. Record actual counts, jitter, gaps, RSSI, resets and exclusions |
| 3 | Verify prior vacancy, test noisy and shifted baselines offline | Stable profile accepted, contamination rejected, drift flagged, update frozen under suspected events |
| 4 | Replay approved activity, interference-only, surrogate and combined trials through [A–E](RESEARCH_EVALUATION_PLAN.md) | Trace predictions, onset, pending, duplicate suppression, confirmations, misses, uncertainty and matched edge coverage |
| 5 | Run local demo login, observe two changing chart snapshots, interrupt WebSocket and resume | Authenticated stream reconnects. No stale data shown as current. Physical dashboard check blocked until a reviewed ingress exists |
| 6 | Trigger synthetic potential fall, exercise cancel and authenticated caregiver acknowledgement on separate events, withhold response on another | Stable IDs, timer transitions, escalation order, retries, duplicate and late receipts in local audit |
| 7 | Simulate internet loss, reject mock primary and then mock LTE, restore service | Mock fallback, undelivered state, retry and deduplication. No external sending |
| 8 | Inject serial outage, reorder and partial frames, reconnect then restart receiver after separate approval | Fault visible, no synthetic substitution, new segment, bounded reconnect and verified board identity |
| 9 | Test host restart and approved controlled supply interruption separately, restore power and link | Record boot reason, gaps, queue loss, profile validity, stale state and recovery time. Check durable host audit against volatile device losses |
| 10 | Compare repeated sustained runs under nominal and constrained resources | Report latency tails, heap, stack, power and watchdog evidence. Stop on heat, repeated resets, unsafe conditions or broken provenance |

Run the [demo](DEMO_MODE_GUIDE.md) separately from physical capture. Never treat the demo stream as the attached device. Before physical dashboard tests require authenticated source binding, isolated storage, raw-data minimization, explicit fault handling and review of the mock-only transport boundary. Agree numeric acceptance criteria before collecting confirmatory evidence. A failed or unobserved checkpoint remains open.
