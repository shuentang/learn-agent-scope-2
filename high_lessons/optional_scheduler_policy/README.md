# Scheduler 与 Resource Access Policy

本课用一个可测试的 asyncio scheduler 说明调度边界，并用真实 AgentScope
`ResourceAccessPolicyBase` 实现租户资源共享规则。

调度器只负责创建、执行、取消运行时任务；持久化记录和跨进程唤醒由真实
`SchedulerManager`、Storage、MessageBus 负责。本课不把内存任务当作重启恢复。

源码依据：`agentscope/app/_manager/_scheduler/_scheduler_manager.py`、
`agentscope/app/access/_policy.py`。

```powershell
agentscope\.venv\Scripts\python.exe -m unittest discover -s high_lessons\optional_scheduler_policy -p test_lesson.py -q
agentscope\.venv\Scripts\python.exe high_lessons\optional_scheduler_policy\demo.py
```
