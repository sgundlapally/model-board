"""Write the public catalog only from checked cards."""

import json
from datetime import datetime, timezone
from pathlib import Path

from .events import Run

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "web" / "models.json"


def publish(check_result, ticket, watch_runs, log_path=None, catalog_path=None):
    catalog_path = Path(catalog_path or CATALOG)
    run = Run(f"{ticket.lower()}-publisher", "Publisher", "release", ticket,
              f"{ticket}: Publish checked model cards to Model Board.",
              log_path)
    run.start()
    if not check_result.get("ok"):
        run.step("other", "publish", "failed", "Checker did not pass. Catalog left unchanged.")
        run.end("error", "Publish refused")
        return {"ok": False, "run_id": run.run_id, "reason": "checker failed"}
    models = []
    run_by_company = {row["company"]: row["run_id"] for row in watch_runs}
    for card in check_result["accepted"]:
        models.append({
            **{k: v for k, v in card.items() if k not in ("found_on_page", "source_excerpt")},
            "watcher_run_id": run_by_company.get(card["company_id"]),
            "checker_run_id": check_result["run_id"],
            "publisher_run_id": run.run_id,
            "ticket": ticket,
        })
    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ticket": ticket,
        "models": models,
    }
    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    catalog_path.write_text(json.dumps(payload, indent=2) + "\n")
    run.step("edit", str(catalog_path.name), "ok", f"Wrote {len(models)} checked models")
    run.end("completed")
    return {"ok": True, "run_id": run.run_id, "count": len(models), "path": str(catalog_path)}
