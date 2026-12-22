# Cellular fallback assessment

Only simulated AT and SMS providers were exercised. No modem, SIM, tower registration, SMS delivery or public emergency contact was used.

Modem.probe requests AT and AT+CEREG? through the AT.exchange protocol. The prototype interprets registration codes 1 and 5 as registered. A timeout, malformed registration or absent port removes the route. A separate SMS.submit gateway takes a stable key, recipient alias, minimal message and timeout. It returns accepted, delivered, failed or unknown. Carrier receipt parsing, destination mapping and modem-specific SMS submission need an approved adapter. Registration alone does not establish SMS availability.

## Regional shortlist

Check the exact SKU against the operator's serving bands at the installation. The following examples use the manufacturer tables for [SIM7600-H](https://en.simcom.com/product/SIM7600X-H.html) and [A7670](https://cn.simcom.com/product/A7670X.html).

| Candidate | Example selection consideration |
|---|---|
| SIM7600E-H | Includes LTE B3, B5, B8 and B40. Check B28 needs before selection. |
| SIM7600G-H R2 | Includes B28 and B40, a candidate for broader regional testing. |
| SIM7600NA-H | North American candidate with B12, B13, B66 and B71. Verify carrier approval. |
| A7670E | Cat 1 option for FDD deployments including B3, B8 and B20. Manufacturer table lists no B40 for E. |
| A7670C | Includes B3, B5, B8 and TDD B40. Check local certification and firmware. |
| A7670SA | Includes B28 and B66 for compatible regional FDD networks. |

No region, carrier or installation coverage was confirmed. Require LTE SMS support on the exact network, SIM plan, firmware and roaming configuration. Never depend on 2G. Evaluate antenna placement, supply transients, serial voltage compatibility, outage power and independent network paths. Before physical testing obtain approval for hardware and test recipients. Never use emergency-service numbers.
