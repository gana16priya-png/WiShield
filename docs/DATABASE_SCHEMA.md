# Storage and migration

backend/store.py implements schema version 1 and creates missing initial tables transactionally where supported. It refuses unknown schema versions. The version is stored in config. This is a bootstrap migration. No downgrade or automatic conversion of older third-party schemas. Back up both databases before upgrades.

Each SQLAlchemy model uses a primary key alias or generated ID, indexed room and indexed epoch time plus a JSON payload. HTTP requests are validated with Pydantic. Relationships and alias checks are application-level.

| Tables | Contents |
|---|---|
| users, caregivers, individuals | Salted scrypt hashes and roles, authorized aliases and preferences, placeholder resident |
| rooms, devices | Room type and name, simulated device role, enabled state, channel and firmware label |
| activities, health | Timestamped inference and availability summaries. Retention 1–365 days |
| profiles | Latest synthetic baseline per room |
| falls, notifications | Read projections of Phase 7 events, history and dispatch jobs |
| audit, config | Access and management audit entries, policy and schema version |

Retention expires only activity and health summaries in the dedicated demo database. It does not erase emergency, audit, credential or calibration records. No raw CSI is written. Phase 7 emergency.sqlite remains authoritative and uses its own schema. SQLAlchemy accepts an alternate WISHIELD_DATABASE_URL. PostgreSQL requires a separately reviewed driver, migration and integration testing. The emergency store remains SQLite. No complete PostgreSQL deployment has been verified.
