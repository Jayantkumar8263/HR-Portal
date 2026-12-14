# Architecture and Data Flow

```text
Browser
  |
  +--> Streamlit dashboard ----------------------+
  |                                              |
  +--> FastAPI /audit (CSV upload)                |
                                                 v
                                        Data validation layer
                                                 |
                                                 v
                                    Fairness metrics + statistics
                                      |         |          |
                                      |         |          +--> Bootstrap CI / tests
                                      |         +-------------> Intersectional groups
                                      +-----------------------> Impact / TPR / FPR
                                                 |
                         +-----------------------+--------------------+
                         |                       |                    |
                    Diagnostics             Optional mitigation    Reporting
                  proxy / PSI / CF          Fairlearn experiment   JSON / PDF
                         |                       |                    |
                         +-----------------------+--------------------+
                                                 |
                                                 v
                                       SQLite audit history
```

## Trust boundaries
- Uploaded CSVs are untrusted input.
- The API enforces a 15 MB request-file limit and optional API-key check.
- The dashboard is intended for local or controlled use.
- SQLite is a prototype history store, not an enterprise multi-tenant database.

## Production architecture upgrades
Use an identity provider, role-based access, tenant isolation, PostgreSQL, secrets management, encryption, immutable audit events, object storage, background workers, observability, backups, data retention controls and formal security/privacy review.
