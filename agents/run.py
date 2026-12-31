"""Run every company watcher, then the checker and publisher."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from .check import check
from .events import LOG
from .publish import publish
from .sources import COMPANIES
from .watch import watch

ROOT = Path(__file__).resolve().parent.parent


def next_ticket(path=None):
    path = Path(path or LOG)
    if not path.exists():
        return "MOD-1"
    tickets = []
    for line in path.read_text().splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        ticket = event.get("ticket") or ""
        if ticket.startswith("MOD-"):
            try:
                tickets.append(int(ticket.split("-")[1]))
            except ValueError:
                continue
    return f"MOD-{(max(tickets) + 1) if tickets else 1}"


def run_all(log_path=None, catalog_path=None):
    log_path = Path(log_path or LOG)
    ticket = next_ticket(log_path)
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    proposals = [watch(company, ticket, log_path) for company in COMPANIES]
    checked = check(proposals, ticket, log_path)
    published = publish(checked, ticket, proposals, log_path, catalog_path)
    summary = {
        "ticket": ticket,
        "started_at": started,
        "watchers": [{"company": p["company"], "ok": p["ok"], "run_id": p["run_id"],
                      "error": p.get("error")} for p in proposals],
        "checker": {"ok": checked["ok"], "run_id": checked["run_id"], "rejected": checked["rejected"]},
        "publisher": published,
    }
    summary_path = Path(log_path).parent / "last-run.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run Model Board agents.")
    parser.parse_args(argv)
    summary = run_all()
    print(json.dumps(summary, indent=2))
    return 0 if summary["publisher"].get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
