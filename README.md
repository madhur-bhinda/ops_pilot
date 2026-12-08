## Local Development

### Prerequisites

- Python virtual environment (`.venv`) with application dependencies installed
- Docker and Docker Compose
- Make
- curl and lsof

### Start OpsPilot

```bash
make up
```

The startup script initializes PostgreSQL, Payment Service and Order Service in dependency order and waits for their health checks.

### Developer Commands

| Command | Description |
|---|---|
| `make up` | Start the ecosystem |
| `make down` | Gracefully stop the ecosystem |
| `make ps` | Inspect service status |
| `make logs` | Stream application logs |
| `make infra` | Start PostgreSQL independently |
| `make order` | Run Order Service in development mode |
| `make payment` | Run Payment Service in development mode |
| `make agent ORDER_ID=...` | Execute MCP order lookup |

### Service Endpoints

| Service | Endpoint |
|---|---|
| Order Service | http://localhost:8000 |
| Payment Service | http://localhost:8001 |
| PostgreSQL | localhost:5432 |

### Operational Features

- Dependency-ordered startup
- PostgreSQL health checks
- Application HTTP health checks
- Port conflict detection
- PID tracking
- Graceful shutdown
- Application log files
- Persistent database storage
- Dynamic MCP tool arguments

### Current Limitations

- Application health checks verify liveness, not dependency readiness.
- Failed startup requires manual cleanup using `make down`.
- Python services currently run locally rather than in containers.
- Integration tests are currently manual.
- Application dependencies must be installed separately.