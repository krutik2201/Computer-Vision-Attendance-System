"""Add performance indexes and timestamps for analytics

Revision ID: 78077f1626ba
Revises: 
Create Date: 2026-06-03 12:45:23.834653
"""
from alembic import op
import sqlalchemy as sa


revision = '78077f1626ba'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add index to attendance_logs.timestamp
    op.create_index(op.f('ix_attendance_logs_timestamp'), 'attendance_logs', ['timestamp'], unique=False)
    
    # Add timestamp and index to recognition_events
    op.add_column('recognition_events', sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.create_index(op.f('ix_recognition_events_timestamp'), 'recognition_events', ['timestamp'], unique=False)
    op.create_index(op.f('ix_recognition_events_result'), 'recognition_events', ['result'], unique=False)
    
    # Add timestamp and index to audit_logs
    op.add_column('audit_logs', sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.create_index(op.f('ix_audit_logs_timestamp'), 'audit_logs', ['timestamp'], unique=False)


def downgrade() -> None:
    # Drop from audit_logs
    op.drop_index(op.f('ix_audit_logs_timestamp'), table_name='audit_logs')
    op.drop_column('audit_logs', 'timestamp')
    
    # Drop from recognition_events
    op.drop_index(op.f('ix_recognition_events_result'), table_name='recognition_events')
    op.drop_index(op.f('ix_recognition_events_timestamp'), table_name='recognition_events')
    op.drop_column('recognition_events', 'timestamp')
    
    # Drop from attendance_logs
    op.drop_index(op.f('ix_attendance_logs_timestamp'), table_name='attendance_logs')
