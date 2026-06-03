from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python_operator import PythonOperator
from airflow.providers.postgres.operators.postgres import PostgresOperator

default_args = {
    'owner': 'data_engineering',
    'depends_on_past': False,
    'start_date': datetime(2026, 1, 1),
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    'cv_attendance_etl_pipeline',
    default_args=default_args,
    description='Extract, Transform, and Load operational attendance data to the Data Warehouse',
    schedule_interval='0 * * * *', # Hourly
    catchup=False,
    max_active_runs=1
)

# Extract Step - Not doing actual logic here but showing structure
def extract_data():
    print("Extracting data from operational database...")
    # Fetch recent attendance, logs, and recognition events

# Transform Step
def transform_data():
    print("Transforming data, resolving anomalies, standardizing...")
    # Cleanse data, apply business logic

# Load Step is handled by PostgresOperator (Data Warehouse load)

extract_task = PythonOperator(
    task_id='extract_operational_data',
    python_callable=extract_data,
    dag=dag,
)

transform_task = PythonOperator(
    task_id='transform_operational_data',
    python_callable=transform_data,
    dag=dag,
)

# Load into Dimension and Fact Tables
load_dim_users_task = PostgresOperator(
    task_id='load_dim_users',
    postgres_conn_id='data_warehouse_conn',
    sql="""
    INSERT INTO warehouse.dim_users (user_id, full_name, email, role, department, is_active)
    SELECT id, full_name, email, 
           (SELECT name FROM roles WHERE id = role_id),
           (SELECT name FROM departments WHERE id = department_id),
           is_active
    FROM public.users
    ON CONFLICT (user_id) DO UPDATE SET 
        full_name = EXCLUDED.full_name,
        role = EXCLUDED.role,
        department = EXCLUDED.department,
        is_active = EXCLUDED.is_active,
        updated_at = CURRENT_TIMESTAMP;
    """,
    dag=dag,
)

load_fact_attendance_task = PostgresOperator(
    task_id='load_fact_attendance',
    postgres_conn_id='data_warehouse_conn',
    sql="""
    INSERT INTO warehouse.fact_attendance 
        (attendance_id, user_id, date, check_in_time, check_out_time, status, duration_minutes, is_late)
    SELECT id, user_id, date, check_in_time, check_out_time, status, duration_minutes, is_late
    FROM public.attendance
    WHERE date >= CURRENT_DATE - INTERVAL '1 day'
    ON CONFLICT (attendance_id) DO UPDATE SET 
        check_out_time = EXCLUDED.check_out_time,
        status = EXCLUDED.status,
        duration_minutes = EXCLUDED.duration_minutes;
    """,
    dag=dag,
)

extract_task >> transform_task >> [load_dim_users_task, load_fact_attendance_task]
