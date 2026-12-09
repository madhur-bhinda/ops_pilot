
## Local Development

### Prerequisites

- Python 3.12
- uv (Python dependency and environment manager)
- Docker and Docker Compose
- Make
- curl and lsof

### Install Dependencies

```bash
uv sync --locked
```

This creates the `.venv` virtual environment and installs
the exact dependency versions specified in `uv.lock`.

### Start OpsPilot

```bash
make up
```

The startup script performs the following steps:

1. Checks for port conflicts.
2. Starts PostgreSQL and waits for it to become healthy.
3. Initializes missing database tables.
4. Starts the Payment Service on port 8001.
5. Starts the Order Service on port 8000.
6. Verifies service health before reporting readiness.

### Check Service Status

```bash
make ps
```

### View Application Logs

```bash
make logs
```

### Stop OpsPilot

```bash
make down
```

Stopping OpsPilot preserves existing PostgreSQL data.

### Reset Local Database

**Warning:** This permanently deletes all local database records.

```bash
make down
docker compose down -v
make up
```

The startup script automatically recreates the required
database tables.

### Database Schema Management

Database initialization currently uses SQLAlchemy's
`metadata.create_all()`.

This creates missing tables without modifying existing
tables or deleting data. Schema migrations using Alembic
are planned for a future release.
