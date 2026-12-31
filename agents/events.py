"""Append A-Proof events for one catalog agent run."""

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / ".data"
LOG = DATA / "events.jsonl"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def append(event, path=None):
    path = Path(path or LOG)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(event) + "\n")
    return event


class Run:
    def __init__(self, run_id, agent, role, ticket, prompt, path=None):
        self.run_id = run_id
        self.agent = agent
        self.role = role
        self.ticket = ticket
        self.prompt = prompt
        self.path = path
        self.seq = 0

    def start(self):
        append({
            "source": "catalog-agent", "kind": "start", "run_id": self.run_id,
            "at": now(), "agent": self.agent, "role": self.role, "ticket": self.ticket,
            "prompt": self.prompt, "app_id": "models",
        }, self.path)

    def step(self, kind, target, status="ok", output=None):
        self.seq += 1
        step = {"seq": self.seq, "kind": kind, "target": target, "status": status, "at": now()}
        if output:
            step["output"] = output[:2000]
        append({
            "source": "catalog-agent", "kind": "step", "run_id": self.run_id,
            "at": step["at"], "step": step,
        }, self.path)
        return step

    def end(self, stop_status="completed", reason=""):
        append({
            "source": "catalog-agent", "kind": "end", "run_id": self.run_id,
            "at": now(), "ended": True, "stop_status": stop_status, "reason": reason,
        }, self.path)
