"""
基于 PostgreSQL 的任务仓储实现。
"""
from __future__ import annotations

import asyncio
import json
from typing import List, Optional

from src.domain.models.task import Task
from src.domain.repositories.task_repository import TaskRepository
from src.infrastructure.persistence.pg_connection import bootstrap_pg_storage, pg_connection


def _row_to_task(row) -> Task:
    payload = dict(row)
    payload["enabled"] = bool(payload["enabled"])
    payload["analyze_images"] = bool(payload["analyze_images"])
    payload["personal_only"] = bool(payload["personal_only"])
    payload["free_shipping"] = bool(payload["free_shipping"])
    payload["is_running"] = bool(payload["is_running"])
    payload["keyword_rules"] = json.loads(payload.pop("keyword_rules_json") or "[]")
    return Task(**payload)


def find_task_by_name_sync(task_name: str) -> Task | None:
    bootstrap_pg_storage()
    with pg_connection() as conn:
        row = conn.execute(
            "SELECT * FROM tasks WHERE task_name = %s ORDER BY id ASC LIMIT 1",
            (task_name,),
        ).fetchone()
    return _row_to_task(row) if row else None


class PostgresTaskRepository(TaskRepository):
    """基于 PostgreSQL 的任务仓储"""

    async def find_all(self) -> List[Task]:
        return await asyncio.to_thread(self._find_all_sync)

    async def find_by_id(self, task_id: int) -> Optional[Task]:
        return await asyncio.to_thread(self._find_by_id_sync, task_id)

    async def save(self, task: Task) -> Task:
        return await asyncio.to_thread(self._save_sync, task)

    async def delete(self, task_id: int) -> bool:
        return await asyncio.to_thread(self._delete_sync, task_id)

    def _find_all_sync(self) -> List[Task]:
        bootstrap_pg_storage()
        with pg_connection() as conn:
            rows = conn.execute("SELECT * FROM tasks ORDER BY id ASC").fetchall()
        return [_row_to_task(row) for row in rows]

    def _find_by_id_sync(self, task_id: int) -> Optional[Task]:
        bootstrap_pg_storage()
        with pg_connection() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = %s", (task_id,)).fetchone()
        return _row_to_task(row) if row else None

    def _save_sync(self, task: Task) -> Task:
        bootstrap_pg_storage()
        with pg_connection() as conn:
            values = self._task_values(task)
            if task.id is None:
                row = conn.execute(
                    """
                    INSERT INTO tasks (
                        task_name, enabled, keyword, description, analyze_images,
                        max_pages, personal_only, min_price, max_price, cron,
                        ai_prompt_base_file, ai_prompt_criteria_file, account_state_file,
                        account_strategy, free_shipping, new_publish_option, region,
                        decision_mode, keyword_rules_json, is_running
                    ) VALUES (
                        %(task_name)s, %(enabled)s, %(keyword)s, %(description)s, %(analyze_images)s,
                        %(max_pages)s, %(personal_only)s, %(min_price)s, %(max_price)s, %(cron)s,
                        %(ai_prompt_base_file)s, %(ai_prompt_criteria_file)s, %(account_state_file)s,
                        %(account_strategy)s, %(free_shipping)s, %(new_publish_option)s, %(region)s,
                        %(decision_mode)s, %(keyword_rules_json)s, %(is_running)s
                    )
                    RETURNING id
                    """,
                    values,
                ).fetchone()
                task_id = int(row["id"])
            else:
                values["id"] = task.id
                conn.execute(
                    """
                    UPDATE tasks SET
                        task_name = %(task_name)s,
                        enabled = %(enabled)s,
                        keyword = %(keyword)s,
                        description = %(description)s,
                        analyze_images = %(analyze_images)s,
                        max_pages = %(max_pages)s,
                        personal_only = %(personal_only)s,
                        min_price = %(min_price)s,
                        max_price = %(max_price)s,
                        cron = %(cron)s,
                        ai_prompt_base_file = %(ai_prompt_base_file)s,
                        ai_prompt_criteria_file = %(ai_prompt_criteria_file)s,
                        account_state_file = %(account_state_file)s,
                        account_strategy = %(account_strategy)s,
                        free_shipping = %(free_shipping)s,
                        new_publish_option = %(new_publish_option)s,
                        region = %(region)s,
                        decision_mode = %(decision_mode)s,
                        keyword_rules_json = %(keyword_rules_json)s,
                        is_running = %(is_running)s
                    WHERE id = %(id)s
                    """,
                    values,
                )
                task_id = task.id
            conn.commit()
        return task.model_copy(update={"id": task_id})

    def _delete_sync(self, task_id: int) -> bool:
        bootstrap_pg_storage()
        with pg_connection() as conn:
            cursor = conn.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
            conn.commit()
        return cursor.rowcount > 0

    def _task_values(self, task: Task) -> dict:
        values = task.model_dump(exclude={"id"})
        values["keyword_rules_json"] = json.dumps(task.keyword_rules or [], ensure_ascii=False)
        values.pop("keyword_rules", None)
        return values
