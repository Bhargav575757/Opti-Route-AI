"""initial schema with security, indexing, and user isolation

Revision ID: 0001_initial_schema
Revises: 
Create Date: 2026-11-24 15:30:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '0001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # Users table
    if 'users' not in tables:
        op.create_table(
            'users',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('email', sa.String(length=255), nullable=False),
            sa.Column('hashed_password', sa.String(length=512), nullable=False),
            sa.Column('full_name', sa.String(length=255), nullable=False),
            sa.Column('role', sa.String(length=50), nullable=True, server_default='user'),
            sa.Column('plan_tier', sa.String(length=50), nullable=True, server_default='free'),
            sa.Column('is_active', sa.Boolean(), nullable=True, server_default='1'),
            sa.Column('api_key', sa.String(length=100), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('api_key')
        )
        op.create_index('ix_users_id', 'users', ['id'], unique=False)
        op.create_index('ix_users_email', 'users', ['email'], unique=True)
        op.create_index('ix_users_role', 'users', ['role'], unique=False)

    # LLM Models table
    if 'llm_models' not in tables:
        op.create_table(
            'llm_models',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('name', sa.String(length=100), nullable=False),
            sa.Column('display_name', sa.String(length=100), nullable=False),
            sa.Column('provider', sa.String(length=50), nullable=False),
            sa.Column('tier', sa.String(length=50), nullable=False),
            sa.Column('cost_per_1k_input', sa.Float(), nullable=False, server_default='0.0015'),
            sa.Column('cost_per_1k_output', sa.Float(), nullable=False, server_default='0.0020'),
            sa.Column('avg_latency_ms', sa.Float(), nullable=False, server_default='450.0'),
            sa.Column('capability_score', sa.Float(), nullable=False, server_default='80.0'),
            sa.Column('is_active', sa.Boolean(), nullable=True, server_default='1'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_llm_models_id', 'llm_models', ['id'], unique=False)
        op.create_index('ix_llm_models_name', 'llm_models', ['name'], unique=True)

    # Chat Sessions table
    if 'chat_sessions' not in tables:
        op.create_table(
            'chat_sessions',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('session_id', sa.String(length=100), nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=True),
            sa.Column('title', sa.String(length=255), nullable=False, server_default='New Conversation'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_chat_sessions_id', 'chat_sessions', ['id'], unique=False)
        op.create_index('ix_chat_sessions_session_id', 'chat_sessions', ['session_id'], unique=True)
        op.create_index('ix_chat_sessions_user_id', 'chat_sessions', ['user_id'], unique=False)

    # Chat Messages table
    if 'chat_messages' not in tables:
        op.create_table(
            'chat_messages',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('session_id', sa.String(length=100), nullable=False),
            sa.Column('role', sa.String(length=20), nullable=False),
            sa.Column('content', sa.Text(), nullable=False),
            sa.Column('model', sa.String(length=100), nullable=True),
            sa.Column('complexity', sa.String(length=50), nullable=True),
            sa.Column('routing_reason', sa.Text(), nullable=True),
            sa.Column('cost_usd', sa.Float(), nullable=True, server_default='0.0'),
            sa.Column('cost_inr', sa.Float(), nullable=True, server_default='0.0'),
            sa.Column('quality_score', sa.Float(), nullable=True),
            sa.Column('cache_hit', sa.Boolean(), nullable=True, server_default='0'),
            sa.Column('latency_ms', sa.Float(), nullable=True, server_default='0.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.ForeignKeyConstraint(['session_id'], ['chat_sessions.session_id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_chat_messages_id', 'chat_messages', ['id'], unique=False)
        op.create_index('ix_chat_messages_session_id', 'chat_messages', ['session_id'], unique=False)

    # Request Logs table
    if 'request_logs' not in tables:
        op.create_table(
            'request_logs',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('request_id', sa.String(length=100), nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=True),
            sa.Column('prompt', sa.Text(), nullable=False),
            sa.Column('response', sa.Text(), nullable=False),
            sa.Column('prompt_length', sa.Integer(), nullable=True, server_default='0'),
            sa.Column('word_count', sa.Integer(), nullable=True, server_default='0'),
            sa.Column('estimated_tokens', sa.Integer(), nullable=True, server_default='0'),
            sa.Column('complexity', sa.String(length=50), nullable=False),
            sa.Column('complexity_confidence', sa.Float(), nullable=True, server_default='0.95'),
            sa.Column('nlp_features', sa.JSON(), nullable=True),
            sa.Column('initial_model', sa.String(length=100), nullable=False),
            sa.Column('selected_model', sa.String(length=100), nullable=False),
            sa.Column('routing_reason', sa.Text(), nullable=True),
            sa.Column('cache_hit', sa.Boolean(), nullable=True, server_default='0'),
            sa.Column('input_tokens', sa.Integer(), nullable=True, server_default='0'),
            sa.Column('output_tokens', sa.Integer(), nullable=True, server_default='0'),
            sa.Column('total_tokens', sa.Integer(), nullable=True, server_default='0'),
            sa.Column('cost', sa.Float(), nullable=True, server_default='0.0'),
            sa.Column('cost_usd', sa.Float(), nullable=True, server_default='0.0'),
            sa.Column('cost_inr', sa.Float(), nullable=True, server_default='0.0'),
            sa.Column('cost_saved', sa.Float(), nullable=True, server_default='0.0'),
            sa.Column('cost_saved_usd', sa.Float(), nullable=True, server_default='0.0'),
            sa.Column('cost_saved_inr', sa.Float(), nullable=True, server_default='0.0'),
            sa.Column('latency_ms', sa.Float(), nullable=True, server_default='0.0'),
            sa.Column('quality_score', sa.Float(), nullable=True, server_default='85.0'),
            sa.Column('quality_status', sa.String(length=20), nullable=True, server_default='PASS'),
            sa.Column('quality_reason', sa.Text(), nullable=True),
            sa.Column('is_escalated', sa.Boolean(), nullable=True, server_default='0'),
            sa.Column('escalation_count', sa.Integer(), nullable=True, server_default='0'),
            sa.Column('escalated_from_model', sa.String(length=100), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_request_logs_id', 'request_logs', ['id'], unique=False)
        op.create_index('ix_request_logs_request_id', 'request_logs', ['request_id'], unique=True)
        op.create_index('ix_request_logs_user_id', 'request_logs', ['user_id'], unique=False)
        op.create_index('ix_request_logs_created_at', 'request_logs', ['created_at'], unique=False)
        op.create_index('ix_request_logs_complexity', 'request_logs', ['complexity'], unique=False)
        op.create_index('ix_request_logs_selected_model', 'request_logs', ['selected_model'], unique=False)

    # Feedback table
    if 'feedback' not in tables:
        op.create_table(
            'feedback',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('request_id', sa.String(length=100), nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=True),
            sa.Column('rating', sa.Integer(), nullable=False),
            sa.Column('comment', sa.Text(), nullable=True),
            sa.Column('model', sa.String(length=100), nullable=True),
            sa.Column('complexity', sa.String(length=50), nullable=True),
            sa.Column('quality_score', sa.Integer(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_feedback_id', 'feedback', ['id'], unique=False)
        op.create_index('ix_feedback_request_id', 'feedback', ['request_id'], unique=False)
        op.create_index('ix_feedback_user_id', 'feedback', ['user_id'], unique=False)

    # Cache Entries table
    if 'cache_entries' not in tables:
        op.create_table(
            'cache_entries',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('cache_key', sa.String(length=255), nullable=False),
            sa.Column('prompt_snippet', sa.String(length=255), nullable=False),
            sa.Column('response_snippet', sa.Text(), nullable=False),
            sa.Column('model_used', sa.String(length=100), nullable=False),
            sa.Column('hit_count', sa.Integer(), nullable=True, server_default='1'),
            sa.Column('estimated_cost_saved', sa.Float(), nullable=True, server_default='0.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.Column('last_accessed_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_cache_entries_id', 'cache_entries', ['id'], unique=False)
        op.create_index('ix_cache_entries_cache_key', 'cache_entries', ['cache_key'], unique=True)
        op.create_index('ix_cache_entries_created_at', 'cache_entries', ['created_at'], unique=False)
        op.create_index('ix_cache_entries_last_accessed_at', 'cache_entries', ['last_accessed_at'], unique=False)

    # System Settings table
    if 'system_settings' not in tables:
        op.create_table(
            'system_settings',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('key', sa.String(length=100), nullable=False),
            sa.Column('value', sa.Text(), nullable=False),
            sa.Column('description', sa.String(length=255), nullable=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index('ix_system_settings_id', 'system_settings', ['id'], unique=False)
        op.create_index('ix_system_settings_key', 'system_settings', ['key'], unique=True)


def downgrade() -> None:
    op.drop_table('system_settings')
    op.drop_table('cache_entries')
    op.drop_table('feedback')
    op.drop_table('request_logs')
    op.drop_table('chat_messages')
    op.drop_table('chat_sessions')
    op.drop_table('llm_models')
    op.drop_table('users')

