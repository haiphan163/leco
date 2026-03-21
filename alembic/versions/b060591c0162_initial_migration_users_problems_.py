"""initial migration: users, problems, submissions, refresh_tokens

Revision ID: b060591c0162
Revises: 
Create Date: 2026-03-21 14:54:01.580028

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSON


# revision identifiers, used by Alembic.
revision: str = 'b060591c0162'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enum types
    difficultylevel = sa.Enum('easy', 'medium', 'hard', name='difficultylevel')
    language = sa.Enum('python', 'javascript', 'java', 'cpp', 'go', 'rust', name='language')
    submissionstatus = sa.Enum(
        'pending', 'accepted', 'wrong_answer', 'time_limit_exceeded',
        'memory_limit_exceeded', 'runtime_error', 'compile_error',
        name='submissionstatus',
    )
    difficultylevel.create(op.get_bind(), checkfirst=True)
    language.create(op.get_bind(), checkfirst=True)
    submissionstatus.create(op.get_bind(), checkfirst=True)

    # Users
    op.create_table(
        'users',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('username', sa.String(), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('bio', sa.String(), server_default='', nullable=False),
        sa.Column('salt', sa.String(), server_default='', nullable=False),
        sa.Column('hashed_password', sa.String(), server_default='', nullable=False),
    )
    op.create_index('ix_users_username', 'users', ['username'], unique=True)
    op.create_index('ix_users_email', 'users', ['email'], unique=True)

    # Problems
    op.create_table(
        'problems',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('slug', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('difficulty', difficultylevel, nullable=False),
        sa.Column('tags', JSON(), server_default='[]', nullable=False),
        sa.Column('examples', JSON(), server_default='[]', nullable=False),
        sa.Column('constraints', sa.String(), server_default='', nullable=False),
        sa.Column('total_submitted', sa.Integer(), server_default='0', nullable=False),
        sa.Column('total_accepted', sa.Integer(), server_default='0', nullable=False),
        sa.Column('acceptance_rate', sa.Float(), server_default='0', nullable=False),
    )
    op.create_index('ix_problems_title', 'problems', ['title'], unique=True)
    op.create_index('ix_problems_slug', 'problems', ['slug'], unique=True)

    # Submissions
    op.create_table(
        'submissions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('problem_id', UUID(as_uuid=True), sa.ForeignKey('problems.id', ondelete='CASCADE'), nullable=False),
        sa.Column('code', sa.Text(), nullable=False),
        sa.Column('language', language, nullable=False),
        sa.Column('status', submissionstatus, server_default='pending', nullable=False),
        sa.Column('runtime_ms', sa.Integer(), nullable=True),
        sa.Column('memory_kb', sa.Integer(), nullable=True),
    )
    op.create_index('ix_submissions_user_id', 'submissions', ['user_id'])
    op.create_index('ix_submissions_problem_id', 'submissions', ['problem_id'])
    op.create_index('ix_submissions_user_problem', 'submissions', ['user_id', 'problem_id'])

    # Refresh tokens
    op.create_table(
        'refresh_tokens',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('token', sa.String(), nullable=False),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked', sa.Boolean(), server_default='false', nullable=False),
    )
    op.create_index('ix_refresh_tokens_token', 'refresh_tokens', ['token'], unique=True)
    op.create_index('ix_refresh_tokens_user_id', 'refresh_tokens', ['user_id'])


def downgrade() -> None:
    op.drop_table('refresh_tokens')
    op.drop_table('submissions')
    op.drop_table('problems')
    op.drop_table('users')

    sa.Enum(name='submissionstatus').drop(op.get_bind(), checkfirst=True)
    sa.Enum(name='language').drop(op.get_bind(), checkfirst=True)
    sa.Enum(name='difficultylevel').drop(op.get_bind(), checkfirst=True)
