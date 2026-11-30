<!-- generated-by: modernprint <version> | commit: <sha> | date: <YYYY-MM-DD> | sampled: <n> files (sample: <level>) | status: draft, review before relying on it -->

# Contracts to freeze before migration

| Contract | Exists today? | Capture method | Stored at | Needed by slice |
|---|---|---|---|---|
| HTTP API | <openapi file / none> | springdoc `/v3/api-docs` or springfox `/v2/api-docs` from the running app | reports/baseline/openapi.json | |
| DB schema | <flyway / liquibase / none> | migrations, or SchemaSpy against a local DB | reports/baseline/schema/ | |
| Messages | | sample payloads + JSON Schema | | |
| Files / batch output | | approval files | | |
