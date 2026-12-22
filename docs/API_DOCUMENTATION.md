# HTTP and WebSocket interface

Use the same origin at http://127.0.0.1:8000. Sign in as admin before visiting /docs or /openapi.json. Swagger UI uses FastAPI's default CDN resources and may require connectivity. Send application/json and X-WiShield set to demo on every POST. No wildcard CORS. The browser stores the HttpOnly SameSite Strict session cookie. It expires in 900 seconds. Login rate limit is ten per minute per host and other HTTP API requests share 180 per minute. Sessions disappear on restart.

| Operation | Contract |
|---|---|
| POST /api/login and /api/logout | Account name and password for login. Logout invalidates the token. |
| GET /api/state and /api/health | Authorized room snapshots, device status and simulated network diagnostics |
| GET /api/history | Inclusive start and end epoch seconds, latest 3000 matching clips |
| GET /api/models | Admin only. Reads existing synthetic evaluation JSON files |
| POST /api/rooms and /api/devices | Admin upsert by alias. One RX and TX per room |
| POST /api/contacts | Admin provisions or resets a caregiver password, room list, priority, channel and acknowledgement rights |
| POST /api/settings | Admin updates confidence, escalation seconds, calibration seconds, retention days, chart sharing and default channel |
| POST /api/events/{id}/{action} | ack for permitted recipients, resolve, cancel and false_alarm for administrators |
| POST /api/demo/{room}/{action} | Admin scenario trigger. See demo guide |
| POST /api/ingest/{room} | Admin only. Simulated Phase 4 schema, 256 frames, Phase 5 metadata required |
| WS /stream | Origin and cookie checked. Same data as state, snapshots every two seconds |

For an ingestion example use scenario(Link("bedroom","bedroom","bedroom-tx","fixture","synthetic-01",setup="bedroom-rx"),"walking","clean",5) from wishield.bathroom.simulation with Link from wishield.calibration.profile. Use unique session aliases. No physical CSI endpoint. Status codes include 401 unauthenticated, 403 denied, 409 conflict, 422 invalid data and 429 throttled. Use the React UI for writes. Swagger defaults do not add the custom header.
