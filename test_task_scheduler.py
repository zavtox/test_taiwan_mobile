
import unittest

from datetime import date, time, datetime

from task_scheduler import (
    UserManager,
    QuotaManager,
    QuotaExceededError,
    StrategyRegistry,
    TaskExecutor,
    Task,
    SyncStrategy
)


class TestTaskScheduler(unittest.TestCase):

    def setUp(self):
        self.users = UserManager()
        self.users.register("alice", 2)

        self.quota = QuotaManager(self.users)

        self.registry = StrategyRegistry()
        self.registry.register("sync", SyncStrategy())

        self.executor = TaskExecutor(
            self.quota,
            self.registry
        )

    def test_quota_limit(self):
        today = date(2026, 12, 29)

        self.assertTrue(
            self.executor.execute(
                Task("T1", "alice", time(12), "sync",
                     {"target": "/data/1"}),
                today
            )
        )

        self.assertTrue(
            self.executor.execute(
                Task("T2", "alice", time(12), "sync",
                     {"target": "/data/2"}),
                today
            )
        )

        self.assertFalse(
            self.executor.execute(
                Task("T3", "alice", time(12), "sync",
                     {"target": "/data/3"}),
                today
            )
        )

        usage = self.quota.get_usage("alice", today)

        self.assertEqual(usage["executed"], 2)
        self.assertEqual(usage["reserved"], 0)

    def test_failed_execution_releases_quota(self):
        today = date(2026, 12, 29)

        task = Task(
            "T1", "alice", time(12), "sync", {}
        )

        self.assertFalse(
            self.executor.execute(task, today)
        )

        usage = self.quota.get_usage("alice", today)

        self.assertEqual(usage["executed"], 0)
        self.assertEqual(usage["reserved"], 0)

    def test_daily_quota_reset(self):
        day1 = date(2026, 12, 29)
        day2 = date(2026, 12, 30)

        self.executor.execute(
            Task("T1", "alice", time(12), "sync",
                 {"target": "/data"}),
            day1
        )

        usage = self.quota.get_usage("alice", day2)

        self.assertEqual(usage["executed"], 0)

    def test_concurrent_quota_protection(self):
        import concurrent.futures

        today = date(2026, 12, 29)

        def reserve():
            try:
                self.quota.reserve("alice", today)
                return True
            except QuotaExceededError:
                return False

        with concurrent.futures.ThreadPoolExecutor(
            max_workers=10
        ) as pool:
            results = list(pool.map(
                lambda _: reserve(), range(10)
            ))

        self.assertEqual(sum(results), 2)


if __name__ == "__main__":
    unittest.main()
