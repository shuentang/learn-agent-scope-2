"""高级第 4 课命令行入口。"""

from __future__ import annotations

import argparse
import json
import sys

from fastapi.testclient import TestClient

from lesson_app.demo_agent import build_demo_agent
from lesson_app.observability import InMemorySessionWriter, setup_local_tracing
from lesson_app.service import create_app


def demo() -> dict:
    exporter = setup_local_tracing()
    sessions = InMemorySessionWriter()
    app = create_app(build_demo_agent, write_session=sessions)
    with TestClient(app) as client:
        response = client.post(
            "/reply/stream", headers={"X-Request-Id": "lesson04-demo"},
            json={"question": "P0302 是什么？", "user_id": "demo-user", "session_id": "demo-session"},
        )
    spans = exporter.get_finished_spans()
    return {
        "status_code": response.status_code,
        "sse_event_count": response.text.count("event: "),
        "span_names": [span.name for span in spans],
        "session_records": len(sessions.records),
        "contains_question": any("P0302 是什么" in str(span.attributes) for span in spans),
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("demo",), default="demo")
    parser.parse_args()
    print(json.dumps(demo(), ensure_ascii=False, indent=2))
