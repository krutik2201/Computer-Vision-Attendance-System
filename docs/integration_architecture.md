# End-to-End System Integration Architecture

## Overview
This document outlines how the modular components of the Computer Vision Attendance System connect and integrate to function as a seamless enterprise-grade application.

## 1. Integration Architecture Diagram

```mermaid
graph TD
    %% Define components
    UI[Frontend: React/Vite Dashboard]
    API[Backend: FastAPI Gateway]
    AI[AI Engine: FastAPI + YOLO/FaceNet]
    DB[(PostgreSQL Database)]
    Redis[(Redis Cache)]
    ETL[Airflow Data Pipelines]
    DWH[(Data Warehouse)]
    Storage[(MinIO Object Storage)]
    Metrics[Prometheus]
    Logs[Loki]

    %% Data Flow
    UI -- "REST (Auth, Attendance, Admin)" --> API
    API -- "HTTP (extract/verify faces)" --> AI
    API -- "SQLAlchemy Async (CRUD)" --> DB
    API -- "Cache/Rate Limiting" --> Redis
    AI -- "Image Storage" --> Storage
    ETL -- "Extract Logs/Events" --> DB
    ETL -- "Load Analytics Data" --> DWH
    API -- "Emit Events" --> ETL
    
    %% Observability
    API -. "Scrape Metrics" .-> Metrics
    AI -. "Scrape Metrics" .-> Metrics
    API -. "Push Logs" .-> Logs
    AI -. "Push Logs" .-> Logs
```

## 2. API Contracts & Connections

### Frontend ↔ Backend
*   **Protocol:** HTTPS / REST API
*   **Authentication:** JWT Bearer tokens with short-lived access and HTTP-only refresh tokens.
*   **Client Implementation:** `axios` instance configured in `frontend/src/api/client.ts` with request interceptors to automatically attach tokens and response interceptors to handle 401s (token refreshing).

### Backend ↔ AI Engine
*   **Protocol:** HTTP REST
*   **Client Implementation:** `AIServiceClient` (`backend/app/clients/ai_client.py`).
*   **Workflow:** When an image is received via `/attendance/mark`, FastAPI delegates the tensor operations (face detection and FaceNet extraction) to the dedicated AI Engine running on port 5000.
*   **Resiliency:** Handled via HTTP timeouts, `httpx.AsyncClient`, and Fallback handling (Circuit Breaker logic embedded in error wrapping).

### Backend ↔ PostgreSQL Database
*   **Protocol:** asyncpg / TCP 5432
*   **Client Implementation:** SQLAlchemy 2.0 AsyncSessions (`backend/app/core/database.py`).
*   **Performance:** Connection pooling configured. Reads cache through Redis, writes commit via transactions.

### Backend ↔ Redis Cache
*   **Protocol:** TCP 6379
*   **Usage:** Token blacklisting, rate limiting, and storing serialized 512-d FaceNet embeddings for 1:N searching to prevent hitting the DB for every recognition attempt (`backend/app/core/redis.py`).

### Data Platform (Airflow) ↔ Database
*   **Workflow:** Airflow is configured via DAGs to pull from the transactional PostgreSQL `attendance_logs` and `recognition_events` tables hourly, upserting them into the isolated Data Warehouse schema (`warehouse.fact_attendance`).

## 3. End-to-End Workflow Validation

1.  **Face Registration:** User hits React UI -> Frontend posts multipart form to FastAPI `/recognition/register-face` -> FastAPI invokes AI Engine `/extract_embeddings` -> DB stores embedding array -> Redis cache invalidated.
2.  **Attendance Marking:** Employee walks past camera -> Feed triggers `/attendance/mark` -> FastAPI streams image to AI Engine -> AI engine returns query embedding -> FastAPI calculates cosine similarity against Redis-cached user embeddings -> Validates matching user ID -> Inserts to `attendance` table -> Triggers Real-Time WebSocket event to Dashboard.
3.  **Analytics:** Airflow wakes up at hour `H` -> Runs `etl_pipeline.py` -> Aggregates the last hour's attendance into `fact_attendance` -> Metabase reads from Data Warehouse.

## 4. Docker & K8s Integration Summary
*   All microservices are explicitly linked via `attendance-network` in `docker-compose.yml`.
*   DNS resolution: Backend reaches Postgres at `postgres:5432`, AI Service at `http://ai-service:5000`, Redis at `redis:6379`.
*   CI/CD pipelines in `.github/workflows/` automate the build -> test -> docker push -> helm deploy workflows.
