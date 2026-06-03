# 🎯 Computer Vision Attendance System

Production-grade backend for automated attendance using facial recognition.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue)
![Docker](https://img.shields.io/badge/Docker-Compose-blue)

---

## Architecture

```
Camera Feed → Face Detection → Face Recognition (FaceNet512) → Attendance Engine → Database → Reports & Analytics
```

```
backend/
├── app/
│   ├── main.py                  # FastAPI entry point
│   ├── core/
│   │   ├── config.py            # Pydantic Settings
│   │   ├── constants.py         # Enums (3 roles, statuses)
│   │   ├── database.py          # Async SQLAlchemy
│   │   ├── security.py          # JWT + bcrypt
│   │   ├── logger.py            # structlog
│   │   ├── redis.py             # Cache client
│   │   └── exceptions.py        # Custom errors + handlers
│   ├── models/
│   │   ├── base.py              # UUID + timestamps + soft-delete mixin
│   │   └── models.py            # 9 ORM models
│   ├── schemas/                 # Pydantic request/response models
│   ├── repositories/repos.py   # SQL queries (isolated from services)
│   ├── services/
│   │   ├── face_recognition.py  # DeepFace + FaceNet512
│   │   ├── attendance.py        # Business rules
│   │   ├── analytics.py         # Dashboard, daily, monthly
│   │   ├── reports.py           # CSV / Excel / PDF export
│   │   └── notifications.py    # Email service
│   ├── api/                     # Route handlers
│   ├── middleware/audit.py      # Audit log middleware
│   ├── tasks/                   # Celery background jobs
│   └── monitoring/metrics.py   # Prometheus metrics
├── tests/                       # Pytest suite (30+ tests)
├── migrations/                  # Alembic
├── Dockerfile
├── requirements.txt
└── .env.example
```

---

## Quick Start

### Docker Compose (recommended)

```bash
cp backend/.env.example backend/.env
docker compose up -d
```

| Service | URL |
|---------|-----|
| API | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Prometheus | http://localhost:9090 |

### Local Development

```bash
cd backend
python -m venv venv && .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env

# Start PostgreSQL + Redis via Docker
docker run -d --name pg -e POSTGRES_USER=attendance_user -e POSTGRES_PASSWORD=attendance_pass -e POSTGRES_DB=attendance_db -p 5432:5432 postgres:16-alpine
docker run -d --name redis -p 6379:6379 redis:7-alpine

# Run server
uvicorn app.main:app --reload --port 8000

# Celery (separate terminal)
celery -A app.tasks.celery_app.celery_app worker --loglevel=info
```

---

## User Roles & Permissions

| Role | Users | Attendance | Reports | Analytics | Cameras |
|------|-------|-----------|---------|-----------|---------|
| **Admin** | Full CRUD | View all | Generate | Full | Manage |
| **Teacher** | View | View all | Generate | View | View |
| **Student** | Own profile | Own history | ❌ | ❌ | ❌ |

---

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register |
| POST | `/api/v1/auth/login` | Login → JWT |
| POST | `/api/v1/auth/refresh` | Refresh token |
| POST | `/api/v1/auth/logout` | Logout |
| POST | `/api/v1/auth/forgot-password` | Request reset |
| POST | `/api/v1/auth/reset-password` | Reset password |

### Users
| POST | `/api/v1/users` | Create user (admin) |
| GET | `/api/v1/users` | List users (admin) |
| GET | `/api/v1/users/{id}` | Get user |
| PUT | `/api/v1/users/{id}` | Update user |
| DELETE | `/api/v1/users/{id}` | Soft-delete |

### Face Recognition
| POST | `/api/v1/recognition/register-face` | Enroll face |
| POST | `/api/v1/recognition/verify` | 1:1 verify |
| POST | `/api/v1/recognition/recognize` | 1:N identify |

### Attendance
| POST | `/api/v1/attendance/mark` | Mark via face |
| GET | `/api/v1/attendance` | List all (admin/teacher) |
| GET | `/api/v1/attendance/{id}` | Get record |
| GET | `/api/v1/attendance/history` | Own history |
| GET | `/api/v1/attendance/user/{id}` | User history |

### Cameras
| POST/GET/PUT/DELETE | `/api/v1/cameras` | CRUD (admin) |

### Analytics
| GET | `/api/v1/analytics/dashboard` | Dashboard stats |
| GET | `/api/v1/analytics/daily` | Daily stats |
| GET | `/api/v1/analytics/monthly` | Monthly stats |

### Reports
| GET | `/api/v1/reports/attendance` | JSON data |
| GET | `/api/v1/reports/export/csv` | CSV download |
| GET | `/api/v1/reports/export/excel` | Excel download |
| GET | `/api/v1/reports/export/pdf` | PDF download |

### System
| GET | `/health` | Health check |
| GET | `/metrics` | Prometheus metrics |

---

## Database Schema (9 tables)

All tables have: `UUID PK`, `created_at`, `updated_at`, `is_deleted`, `deleted_at`

- **roles** — admin, teacher, student
- **departments** — academic departments
- **users** — email, password, roll_number, face_registered flag
- **face_embeddings** — 512-dim FaceNet vectors (ARRAY[Float])
- **cameras** — name, location, IP, stream URL, status
- **attendance** — unique(user, date), check_in/out, late flag
- **attendance_logs** — raw event log for each scan
- **recognition_events** — every recognition attempt (success + failure)
- **audit_logs** — every API request logged

---

## Face Recognition Pipeline

```
Upload Image
    ↓
Quality Validation (min 100×100, blur check)
    ↓
Face Detection (RetinaFace)
    ↓
Embedding Extraction (FaceNet512 → 512-dim vector)
    ↓
Cosine Distance vs. Stored Embeddings
    ↓
Identity Resolution (threshold: 0.6)
```

Embeddings are cached in Redis for 5 minutes to speed up lookups.

---

## Testing

```bash
cd backend
pytest                              # Run all tests
pytest tests/test_auth.py -v        # Auth tests only
pytest --cov=app --cov-report=html  # Coverage report
```

---

## Environment Variables

Copy `.env.example` → `.env` and set:

| Variable | Purpose | Change in production? |
|----------|---------|----------------------|
| `SECRET_KEY` | App secret | ✅ Yes |
| `JWT_SECRET_KEY` | Access tokens | ✅ Yes |
| `JWT_REFRESH_SECRET_KEY` | Refresh tokens | ✅ Yes |
| `POSTGRES_PASSWORD` | DB password | ✅ Yes |
| `SMTP_USER` / `SMTP_PASSWORD` | Email | ✅ Yes |
| `FACE_RECOGNITION_THRESHOLD` | Match sensitivity | Optional |

---

## License

MIT
