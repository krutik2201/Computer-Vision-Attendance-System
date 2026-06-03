from datetime import timedelta
from feast import Entity, FeatureView, Field, ValueType
from feast.types import Float32, Int64, String
from feast.infra.offline_stores.contrib.postgres_offline_store.postgres_source import PostgreSQLSource

# Entity: User
user_entity = Entity(name="user", join_keys=["user_id"])

# Data Source for User Face Embeddings (Features)
user_embeddings_source = PostgreSQLSource(
    name="user_face_embeddings",
    query="SELECT user_id, embedding, confidence, updated_at as event_timestamp FROM public.face_embeddings",
    timestamp_field="event_timestamp",
)

# Feature View for User Embeddings
user_embeddings_fv = FeatureView(
    name="user_embeddings",
    entities=[user_entity],
    ttl=timedelta(days=3650),  # Features valid for a long time
    schema=[
        Field(name="embedding", dtype=String), # ARRAY(Float) mapped to String/Bytes in basic feast, or specific Array type
        Field(name="confidence", dtype=Float32),
    ],
    online=True,
    source=user_embeddings_source,
    tags={"team": "cv_ml", "project": "attendance_recognition"},
)

# Data Source for User Attendance Stats (Behavioral Features)
user_stats_source = PostgreSQLSource(
    name="user_attendance_stats",
    query="""
        SELECT 
            user_id,
            COUNT(case when status='late' then 1 end) as late_count_30d,
            AVG(duration_minutes) as avg_duration_30d,
            CURRENT_TIMESTAMP as event_timestamp
        FROM warehouse.fact_attendance
        WHERE date >= CURRENT_DATE - INTERVAL '30 days'
        GROUP BY user_id
    """,
    timestamp_field="event_timestamp",
)

user_stats_fv = FeatureView(
    name="user_attendance_stats",
    entities=[user_entity],
    ttl=timedelta(days=1),
    schema=[
        Field(name="late_count_30d", dtype=Int64),
        Field(name="avg_duration_30d", dtype=Float32),
    ],
    online=True,
    source=user_stats_source,
    tags={"team": "analytics", "project": "attendance_behavior"},
)
