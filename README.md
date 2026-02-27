# Internal HR API

REST API for managing employee records, payroll data, and access reports.
Used internally by HR and Finance teams.

## Stack
- Python 3.11 / Flask
- PostgreSQL (via SQLAlchemy)
- JWT authentication
- Redis session cache

## Setup

```bash
pip install -r requirements.txt
export FLASK_APP=app.py
export FLASK_ENV=development
flask run
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /auth/login | Authenticate and receive JWT |
| GET | /api/users | List employees |
| GET | /api/users/<id> | Get employee record |
| POST | /api/users | Create employee |
| PUT | /api/users/<id> | Update employee |
| GET | /api/reports/payroll | Payroll summary (Finance only) |
| GET | /api/reports/audit | Audit log (Admin only) |

## Roles
- `employee` — read own record
- `hr` — read/write all employee records
- `finance` — access payroll reports
- `admin` — full access including audit logs
