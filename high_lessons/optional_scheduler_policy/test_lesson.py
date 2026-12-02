import asyncio
import unittest

from agentscope.app.access import ResourceKind, ResourcePermission, ResourceRef
from lesson import LocalScheduler, SharedResourcePolicy


class SchedulerPolicyLessonTests(unittest.IsolatedAsyncioTestCase):
    async def test_schedule_runs_once(self):
        scheduler = LocalScheduler()
        handle = scheduler.create(lambda: asyncio.sleep(0, result="ran"))
        self.assertEqual(await scheduler.wait(handle), "ran")

    async def test_schedule_can_be_cancelled(self):
        scheduler = LocalScheduler()

        async def slow():
            await asyncio.sleep(10)

        handle = scheduler.create(slow)
        self.assertTrue(scheduler.cancel(handle))
        with self.assertRaises(asyncio.CancelledError):
            await scheduler.wait(handle)
        await scheduler.shutdown()

    async def test_same_tenant_and_shared_cross_tenant_access(self):
        ref = ResourceRef(
            kind=ResourceKind.AGENT,
            owner_id="tenant-a",
            resource_id="agent-1",
            permission=ResourcePermission.EDIT,
        )
        policy = SharedResourcePolicy({"tenant-b": [ref]})
        own = await policy.list_accessible("tenant-a", ResourceKind.AGENT, None)
        shared = await policy.list_accessible("tenant-b", ResourceKind.AGENT, None)
        self.assertEqual(own, [])
        self.assertEqual(shared, [ref])
        self.assertTrue(await policy.can_edit("tenant-b", ResourceKind.AGENT, "tenant-a", "agent-1", None))
        self.assertFalse(await policy.can_edit("tenant-c", ResourceKind.AGENT, "tenant-a", "agent-1", None))


if __name__ == "__main__":
    unittest.main()
