
from __future__ import annotations

import logging
import threading

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime, time
from typing import Any
from concurrent.futures import ThreadPoolExecutor, as_completed


# =========================================================
# LOGGING CONFIGURATION
# =========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

logger = logging.getLogger("TaskScheduler")


# =========================================================
# USER & QUOTA MANAGEMENT
# =========================================================

@dataclass
class User:
    username: str
    daily_quota: int


@dataclass
class QuotaUsage:
    usage_date: date
    executed: int = 0
    reserved: int = 0


class QuotaExceededError(Exception):
    pass


class UserManager:

    def __init__(self):
        self._users: dict[str, User] = {}

    def register(self, username: str, quota: int):
        if quota < 0:
            raise ValueError("Quota cannot be negative")

        if username in self._users:
            raise ValueError(f"User already exists: {username}")

        self._users[username] = User(username, quota)

    def get_user(self, username: str) -> User:
        if username not in self._users:
            raise ValueError(f"User not found: {username}")

        return self._users[username]


class QuotaManager:

    def __init__(self, user_manager: UserManager):
        self.user_manager = user_manager
        self._usage: dict[str, QuotaUsage] = {}
        self._lock = threading.Lock()

    def _get_usage(self, username: str, today: date):
        usage = self._usage.get(username)

        if usage is None or usage.usage_date != today:
            usage = QuotaUsage(usage_date=today)
            self._usage[username] = usage

        return usage

    def reserve(self, username: str, today: date):
        with self._lock:
            user = self.user_manager.get_user(username)
            usage = self._get_usage(username, today)

            if usage.executed + usage.reserved >= user.daily_quota:
                raise QuotaExceededError(
                    f"{username} exceeded daily quota"
                )

            usage.reserved += 1

    def commit(self, username: str, today: date):
        with self._lock:
            usage = self._get_usage(username, today)
            usage.reserved -= 1
            usage.executed += 1

    def release(self, username: str, today: date):
        with self._lock:
            usage = self._get_usage(username, today)
            usage.reserved -= 1

    def get_usage(self, username: str, today: date):
        with self._lock:
            usage = self._get_usage(username, today)

            return {
                "executed": usage.executed,
                "reserved": usage.reserved,
                "quota": self.user_manager.get_user(
                    username
                ).daily_quota
            }


# =========================================================
# TASK DATA MODEL
# =========================================================

@dataclass
class Task:
    task_id: str
    username: str
    execution_time: time
    action: str
    parameters: dict[str, Any] = field(default_factory=dict)

    last_run_date: date | None = None


# =========================================================
# ACTION STRATEGY INTERFACE
# =========================================================

class TaskStrategy(ABC):

    @abstractmethod
    def execute(self, parameters: dict[str, Any]) -> None:
        pass


class SyncStrategy(TaskStrategy):

    def execute(self, parameters: dict[str, Any]):
        target = parameters["target"]
        logger.info("Syncing target: %s", target)


class BackupStrategy(TaskStrategy):

    def execute(self, parameters: dict[str, Any]):
        target = parameters["target"]
        logger.info("Backing up target: %s", target)


class DeleteStrategy(TaskStrategy):

    def execute(self, parameters: dict[str, Any]):
        target = parameters["target"]
        logger.info("Simulating deletion of: %s", target)


# =========================================================
# STRATEGY REGISTRY
# =========================================================

class StrategyRegistry:

    def __init__(self):
        self._strategies: dict[str, TaskStrategy] = {}

    def register(self, action: str, strategy: TaskStrategy):
        self._strategies[action] = strategy

    def get(self, action: str) -> TaskStrategy:
        if action not in self._strategies:
            raise ValueError(f"Unknown action: {action}")

        return self._strategies[action]


# =========================================================
# TASK EXECUTOR
# =========================================================

class TaskExecutor:

    def __init__(
        self,
        quota_manager: QuotaManager,
        registry: StrategyRegistry
    ):
        self.quota_manager = quota_manager
        self.registry = registry

    def execute(self, task: Task, today: date):

        reserved = False

        try:
            self.quota_manager.reserve(task.username, today)
            reserved = True

            strategy = self.registry.get(task.action)

            logger.info(
                "Executing task=%s user=%s action=%s params=%s",
                task.task_id,
                task.username,
                task.action,
                task.parameters
            )

            strategy.execute(task.parameters)

            self.quota_manager.commit(task.username, today)
            reserved = False

            logger.info(
                "Task completed successfully: %s",
                task.task_id
            )

            return True

        except QuotaExceededError as exc:
            logger.warning(
                "Quota rejected task=%s: %s",
                task.task_id,
                exc
            )
            return False

        except Exception:
            logger.exception(
                "Task execution failed: %s",
                task.task_id
            )
            return False

        finally:
            if reserved:
                self.quota_manager.release(task.username, today)


# =========================================================
# SCHEDULER
# =========================================================

class Scheduler:

    def __init__(
        self,
        executor: TaskExecutor,
        max_workers: int = 4
    ):
        self.executor = executor
        self.tasks: list[Task] = []
        self.max_workers = max_workers
        self._lock = threading.Lock()

    def add_task(self, task: Task):
        with self._lock:
            self.tasks.append(task)

        logger.info("Task registered: %s", task.task_id)

    def run_pending(self, now: datetime | None = None):

        now = now or datetime.now()
        today = now.date()

        with self._lock:
            due_tasks = [
                task for task in self.tasks
                if task.execution_time <= now.time()
                and task.last_run_date != today
            ]

            # Claim tasks to prevent duplicate scheduling.
            for task in due_tasks:
                task.last_run_date = today

        if not due_tasks:
            logger.info("No pending tasks")
            return

        with ThreadPoolExecutor(
            max_workers=self.max_workers
        ) as pool:

            futures = {
                pool.submit(
                    self.executor.execute, task, today
                ): task
                for task in due_tasks
            }

            for future in as_completed(futures):
                task = futures[future]

                try:
                    future.result()
                except Exception:
                    logger.exception(
                        "Unexpected scheduler error: %s",
                        task.task_id
                    )


# =========================================================
# APPLICATION BOOTSTRAP
# =========================================================

def main():

    users = UserManager()
    users.register("alice", quota=3)
    users.register("bob", quota=5)

    quota = QuotaManager(users)

    registry = StrategyRegistry()
    registry.register("sync", SyncStrategy())
    registry.register("backup", BackupStrategy())
    registry.register("delete", DeleteStrategy())

    executor = TaskExecutor(quota, registry)
    scheduler = Scheduler(executor)

    # Multiple tasks belonging to the same user are supported.
    scheduler.add_task(Task(
        task_id="T001",
        username="alice",
        execution_time=time(12, 0),
        action="sync",
        parameters={"target": "/data/x"}
    ))

    scheduler.add_task(Task(
        task_id="T002",
        username="bob",
        execution_time=time(12, 0),
        action="backup",
        parameters={"target": "/srv/y"}
    ))

    scheduler.add_task(Task(
        task_id="T003",
        username="alice",
        execution_time=time(12, 0),
        action="delete",
        parameters={"target": "/tmp/z"}
    ))

    # Simulate scheduler execution.
    scheduler.run_pending(
        datetime.now().replace(hour=12, minute=0)
    )

    logger.info(
        "Alice quota: %s",
        quota.get_usage("alice", date.today())
    )


if __name__ == "__main__":
    main()
