# Size XS on Docker Compose

Size XS is the smallest Obsrv install: one machine, Docker Compose, for trials and demos. It is the quickstart in this folder without Keycloak and without master data. Master data and the Kafka and PostgreSQL connectors can be added on the same machine.

**Contents:** [1. What is included](#1-what-is-included) · [2. Requirements](#2-requirements) · [3. Install](#3-install) · [4. Add master data and connectors](#4-add-master-data-and-connectors) · [5. Check it works](#5-check-it-works) · [6. Stop, start, reset](#6-stop-start-reset) · [7. Known limitations](#7-known-limitations)

---

## 1. What is included

| Block | Services | XS | Add-on |
|---|---|:-:|:-:|
| Console and APIs | web-console, dataset-api, command-api, nginx | ✔ | |
| Ingestion | Kafka, ZooKeeper, Flink unified pipeline, Valkey dedup and denorm | ✔ | |
| Real-time analytics | Druid | ✔ | |
| Metadata | PostgreSQL | ✔ | |
| Metrics | Prometheus, node-exporter | ✔ | |
| Master data | cache-indexer | | `masterdata` |
| Kafka connector | Kafka connector (Flink) | | `connector-kafka` |
| PostgreSQL connector | JDBC connector (Spark) | | `connector-postgres` |

Not in XS: Keycloak (the console uses its built-in login), object storage, lakehouse, Grafana, Superset.

## 2. Requirements

| | XS | XS + master data + Kafka + PostgreSQL |
|---|---|---|
| CPU given to Docker | 4 | 6 |
| Memory given to Docker | 6 GB | 10 GB |
| Free disk | 15 GB | 20 GB |
| Memory in use (measured) | about 4.4 GiB | about 6.3 GiB, plus about 0.5–1 GiB while the PostgreSQL job runs |

- Docker Engine or Docker Desktop with **Compose v2.24.4 or later** (the XS file uses `!override`).
- Free ports: `3000`, `5432`, `6379`, `6380`, `8000`, `8080`, `8081`, `8181`, `8182`, `8888`, `9090`, `29092`.
- Internet access on first start: images, and the connector packages from GitHub releases.

## 3. Install

**3.1 Get the code**

```bash
git clone https://github.com/Sanketika-Obsrv/obsrv-automation.git
cd obsrv-automation/local-compose
```

**3.2 Create the login keys (once)**

```bash
mkdir -p secrets
openssl genrsa -out secrets/private.pem 2048
openssl rsa -in secrets/private.pem -pubout -out secrets/public.pem
./scripts/gen-token-env.sh
```

**3.3 Choose XS**

```bash
export COMPOSE_FILE=docker-compose.yaml:docker-compose.xs.yaml
export COMPOSE_PROFILES=druid,flink,metrics
```

Docker Compose reads both variables, so the commands below are plain `docker compose`. To keep them, put the same two lines (without `export`) in `.env`.

**3.4 Start**

```bash
docker compose up -d
```

First start takes about 10 minutes (image downloads, Druid and Flink start-up).

**3.5 Open the console**

- URL: http://localhost:8080/console
- Login: `obsrv_admin` / `enDoPvTAxFSd`

## 4. Add master data and connectors

Add the profiles you need, and the connectors file for either connector. Then run `docker compose up -d` again; only the new services start.

| To add | Add to `COMPOSE_PROFILES` | Add to `COMPOSE_FILE` | Extra memory (measured) |
|---|---|---|---|
| Master data | `masterdata` | — | about 0.9 GiB |
| Kafka connector | `connector-kafka` | `docker-compose.connectors.yaml` | about 0.95 GiB |
| PostgreSQL connector | `connector-postgres` | `docker-compose.connectors.yaml` | about 40 MiB between runs |

All three:

```bash
export COMPOSE_FILE=docker-compose.yaml:docker-compose.xs.yaml:docker-compose.connectors.yaml
export COMPOSE_PROFILES=druid,flink,metrics,masterdata,connector-kafka,connector-postgres
docker compose up -d
```

**What happens**

- `connector-register` registers the Kafka connector and the JDBC connector (PostgreSQL and MySQL) through command-api, from their GitHub releases. They then appear in the console's connector list.
- When a dataset with the **Kafka** connector is published, `kafka-connector-submit` starts its job within 30 seconds.
- When a dataset with the **PostgreSQL** connector is published, `jdbc-connector-runner` reads the table every 2 minutes.
- After publishing a **master dataset**, restart the cache indexer once; it only finds master-data topics when it starts:

  ```bash
  docker compose restart cache-indexer-jobmanager cache-indexer-taskmanager
  ```

**Connector settings in the console** (Create Dataset → choose the connector)

| Connector | Field | Value for a source inside this stack |
|---|---|---|
| Kafka | Kafka Brokers | `kafka:9092` |
| | Kafka Topic | the source topic, for example `orders-source` |
| PostgreSQL | Host / Port | `postgres` / `5432` |
| | Database Username / Password | the source database's user |
| | Database Name / Table Name | the source database and table |
| | Timestamp Column | a timestamp column in that table |

## 5. Check it works

All from the console:

1. **Create Dataset** → Skip connectors → upload a JSON sample → Schema, Processing, Storage (Druid) → Save → **Publish**.
2. Open the dataset's **Create Events** page, send a few events, and check the row count rises in the Druid console (http://localhost:8888, `admin` / `admin123`).
3. Connectors: create a dataset with the Kafka or PostgreSQL connector, publish it, and send data to the source topic or table. Rows reach Druid within 30 seconds (Kafka) or 2 minutes (PostgreSQL).

Running services: `docker compose ps`. Memory per service: `docker stats --no-stream`.

## 6. Stop, start, reset

| Action | Command |
|---|---|
| Stop, keep data | `docker compose stop` |
| Start again | `docker compose up -d` |
| Remove containers, keep data | `docker compose down` |
| Remove everything, including data | `docker compose down -v` |

`COMPOSE_FILE` and `COMPOSE_PROFILES` must be set (or in `.env`) for these to cover the same services.

## 7. Known limitations

| Limitation | Effect | Status |
|---|---|---|
| The pinned console image (1.4.2) uploads the sample file to object storage | Create Dataset in the console fails with `FILES_GENERATE_URL_FAILURE`; create datasets through the API | Fixed by `FILE_UPLOAD_ENABLED` in obsrv-web-console#192; needs a console image that includes it |
| Console 2.3.0 sends `script-src 'self'` | The connector configuration page is blank | Fixed in obsrv-web-console#193 |
| `scripts/sample-dataset.sh` logs in through Keycloak | It does not run on XS | Use the console, or the full quickstart |
| A new master dataset is not picked up until the cache indexer restarts | Master records stay out of Valkey | Restart it after publishing (section 4) |
| Connectors are registered from their GitHub releases | Console **Add Connector** is not used on XS | Only Kafka and PostgreSQL/MySQL are set up |
