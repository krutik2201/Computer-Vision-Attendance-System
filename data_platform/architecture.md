# Computer Vision Attendance System - Data Platform Architecture

This document outlines the Data Platform architecture designed for scalability, analytics, and machine learning.

## Architecture Diagram

```mermaid
graph TD
    subgraph Operational Data Store
        DB[(PostgreSQL\nFastAPI DB)]
    end

    subgraph Data Extraction & Orchestration
        Airflow[Airflow DAGs]
    end

    subgraph Data Warehouse
        DWH[(PostgreSQL/Redshift\nWarehouse)]
        DimUsers[dim_users]
        DimCameras[dim_cameras]
        DimTime[dim_time]
        FactAttendance[fact_attendance]
        FactRecognition[fact_recognition_events]
        DWH --- DimUsers
        DWH --- DimCameras
        DWH --- DimTime
        DWH --- FactAttendance
        DWH --- FactRecognition
    end

    subgraph Data Quality & Governance
        GE[Great Expectations]
    end

    subgraph ML Feature Store
        Feast[Feast]
        OnlineFS[(Redis\nOnline Store)]
        OfflineFS[(PostgreSQL\nOffline Store)]
        Feast --- OnlineFS
        Feast --- OfflineFS
    end

    subgraph Analytics & Reporting
        Metabase[Metabase / Superset]
    end

    DB -->|ETL / ELT| Airflow
    Airflow -->|Load| DWH
    DWH -->|Validation| GE
    DWH -->|Batch Features| OfflineFS
    OfflineFS -->|Materialize| OnlineFS
    DWH -->|Dashboards| Metabase
    
    style DB fill:#34a853,stroke:#fff,stroke-width:2px,color:#fff
    style DWH fill:#4285f4,stroke:#fff,stroke-width:2px,color:#fff
    style Airflow fill:#fbbc05,stroke:#fff,stroke-width:2px,color:#000
    style Feast fill:#ea4335,stroke:#fff,stroke-width:2px,color:#fff
    style GE fill:#ff6d00,stroke:#fff,stroke-width:2px,color:#fff
```

## Components Summary

1. **Operational Database**: Highly normalized, transaction-focused database backing the FastAPI application. Includes performance indexes on high-volume tables (`recognition_events`, `attendance_logs`, `audit_logs`).
2. **Airflow ETL**: Automates hourly extraction of transactional data to the Data Warehouse, resolving conflicts using UPSERT (`ON CONFLICT`).
3. **Data Warehouse**: Star-schema optimized for fast analytical queries. Contains Fact tables for attendance/recognition events and Dimension tables for users and cameras.
4. **Data Quality Framework (Great Expectations)**: Validates incoming data ensuring missing values, bounds, and categorical constraints are strictly enforced before reporting.
5. **Feature Store (Feast)**: Serves machine learning models with point-in-time correct training data (Offline Store) and low-latency inference data (Online Store), e.g., rolling averages of user attendance, embeddings, and drift stats.
6. **Analytics Layer**: Connects to the warehouse to provide rich, interactive visualizations without loading the operational DB.
