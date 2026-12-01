"""
PostgreSQL 连接与 schema 初始化。
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.rows import dict_row


DEFAULT_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/goofish"


SCHEMA_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS app_metadata (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS tasks (
        id SERIAL PRIMARY KEY,
        task_name TEXT NOT NULL,
        enabled BOOLEAN NOT NULL,
        keyword TEXT NOT NULL,
        description TEXT,
        analyze_images BOOLEAN NOT NULL,
        max_pages INTEGER NOT NULL,
        personal_only BOOLEAN NOT NULL,
        min_price TEXT,
        max_price TEXT,
        cron TEXT,
        ai_prompt_base_file TEXT NOT NULL,
        ai_prompt_criteria_file TEXT NOT NULL,
        account_state_file TEXT,
        account_strategy TEXT NOT NULL,
        free_shipping BOOLEAN NOT NULL,
        new_publish_option TEXT,
        region TEXT,
        decision_mode TEXT NOT NULL,
        keyword_rules_json TEXT NOT NULL,
        is_running BOOLEAN NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS result_items (
        id SERIAL PRIMARY KEY,
        result_filename TEXT NOT NULL,
        keyword TEXT NOT NULL,
        task_name TEXT NOT NULL,
        crawl_time TEXT NOT NULL,
        publish_time TEXT,
        price DOUBLE PRECISION,
        price_display TEXT,
        item_id TEXT,
        title TEXT,
        link TEXT,
        link_unique_key TEXT NOT NULL,
        seller_nickname TEXT,
        is_recommended BOOLEAN NOT NULL,
        analysis_source TEXT,
        keyword_hit_count INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'active',
        raw_json TEXT NOT NULL,
        UNIQUE(result_filename, link_unique_key)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS price_snapshots (
        id SERIAL PRIMARY KEY,
        keyword_slug TEXT NOT NULL,
        keyword TEXT NOT NULL,
        task_name TEXT NOT NULL,
        snapshot_time TEXT NOT NULL,
        snapshot_day TEXT NOT NULL,
        run_id TEXT NOT NULL,
        item_id TEXT NOT NULL,
        title TEXT,
        price DOUBLE PRECISION NOT NULL,
        price_display TEXT,
        tags_json TEXT NOT NULL,
        region TEXT,
        seller TEXT,
        publish_time TEXT,
        link TEXT,
        UNIQUE(keyword_slug, run_id, item_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS result_blacklist_rules (
        result_filename TEXT PRIMARY KEY,
        blacklist_keywords_json TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_tasks_name ON tasks(task_name)",
    "CREATE INDEX IF NOT EXISTS idx_results_filename_crawl"
    " ON result_items(result_filename, crawl_time DESC)",
    "CREATE INDEX IF NOT EXISTS idx_results_filename_publish"
    " ON result_items(result_filename, publish_time DESC)",
    "CREATE INDEX IF NOT EXISTS idx_results_filename_price"
    " ON result_items(result_filename, price DESC)",
    "CREATE INDEX IF NOT EXISTS idx_results_filename_recommended"
    " ON result_items(result_filename, is_recommended, analysis_source, crawl_time DESC)",
    "CREATE INDEX IF NOT EXISTS idx_results_filename_status_crawl"
    " ON result_items(result_filename, status, crawl_time DESC)",
    "CREATE INDEX IF NOT EXISTS idx_snapshots_keyword_time"
    " ON price_snapshots(keyword_slug, snapshot_time DESC)",
    "CREATE INDEX IF NOT EXISTS idx_snapshots_keyword_item_time"
    " ON price_snapshots(keyword_slug, item_id, snapshot_time DESC)",
)


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)


def init_schema(conn: psycopg.Connection) -> None:
    for statement in SCHEMA_STATEMENTS:
        conn.execute(statement)
    conn.commit()


def bootstrap_pg_storage() -> None:
    with pg_connection() as conn:
        init_schema(conn)


@contextmanager
def pg_connection() -> Iterator[psycopg.Connection]:
    conn = psycopg.connect(get_database_url(), row_factory=dict_row)
    try:
        yield conn
    finally:
        conn.close()
