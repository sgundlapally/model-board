"""One company watcher: fetch official pages and propose model cards."""

from .events import Run
from .extract import extract_company
from .fetch import fetch


def watch(company, ticket, log_path=None):
    run_id = f"{ticket.lower()}-{company['id']}"
    run = Run(run_id, company["agent"], "requirements", ticket,
              f"{ticket}: Gather current {company['name']} models from official pages.",
              log_path)
    run.start()
    pages = []
    try:
        for url in company["pages"]:
            text = fetch(url)
            pages.append({"url": url, "text": text})
            run.step("read", url, "ok", f"Read {len(text)} characters from {url}")
        models = extract_company(pages, company)
        missing = [m["name"] for m in models if not m["found_on_page"]]
        if missing:
            run.step("other", "extract", "failed", "Not found on source: " + ", ".join(missing))
            run.end("error", "Source page did not name every watched model")
            return {"ok": False, "run_id": run_id, "company": company["id"], "models": models,
                    "pages": pages, "error": "missing models"}
        run.step("other", "extract", "ok", f"Proposed {len(models)} {company['name']} models")
        run.end("completed")
        return {"ok": True, "run_id": run_id, "company": company["id"], "models": models, "pages": pages}
    except Exception as error:
        run.step("read", company["pages"][0], "failed", str(error))
        run.end("error", str(error))
        return {"ok": False, "run_id": run_id, "company": company["id"], "models": [],
                "pages": pages, "error": str(error)}
