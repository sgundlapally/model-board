"""Hold back any proposed field the source page does not support."""

from .events import Run
from .extract import section_for


def _has_price(text, value):
    if value is None:
        return True
    whole = str(int(value)) if float(value).is_integer() else None
    variants = {f"{value:.2f}", f"{value:g}", f"${value:.2f}", f"${value:g}"}
    if whole:
        variants.update({whole, f"${whole}", f"${whole}.00"})
    return any(v in text for v in variants)


def _has_context(text, value):
    if not value:
        return True
    compact = value.replace(" ", "")
    blob = text.replace(" ", "")
    if compact.lower() in blob.lower():
        return True
    if compact.lower().endswith("k"):
        number = compact[:-1]
        if f"{number}k" in blob.lower() or f"{number}K" in text:
            return True
    if compact.endswith("M"):
        number = compact[:-1]
        try:
            tokens = int(float(number) * 1_000_000)
            if f"{tokens:,}" in text or str(tokens) in text:
                return True
        except ValueError:
            return False
    return False


def check_card(card, source_text, others):
    problems = []
    spec = {"name": card["name"], "api_id": card["api_id"]}
    section = section_for(source_text, spec, others)
    if not card.get("found_on_page") or not section:
        problems.append(f"{card['name']} is not named on the source page")
        return problems
    if card["name"] not in source_text and card["api_id"] not in source_text:
        problems.append(f"{card['name']} name missing from source")
    if card.get("input_price") is not None and not _has_price(section, card["input_price"]):
        problems.append(f"{card['name']} input price {card['input_price']} not in its source section")
    if card.get("output_price") is not None and not _has_price(section, card["output_price"]):
        problems.append(f"{card['name']} output price {card['output_price']} not in its source section")
    if card.get("context") and not _has_context(section, card["context"]) and not _has_context(source_text, card["context"]):
        problems.append(f"{card['name']} context {card['context']} not on source")
    return problems


def check(proposals, ticket, log_path=None):
    run = Run(f"{ticket.lower()}-checker", "Checker", "test", ticket,
              f"{ticket}: Check every proposed field against the official source page.",
              log_path)
    run.start()
    accepted = []
    rejected = []
    for proposal in proposals:
        source_text = "\n".join(page["text"] for page in proposal.get("pages") or [])
        others = []
        for card in proposal.get("models") or []:
            others.extend([card["name"], card["api_id"]])
        run.step("read", proposal["company"], "ok" if proposal.get("ok") else "failed",
                 proposal.get("error") or f"{len(proposal.get('models') or [])} proposed cards")
        if not proposal.get("ok"):
            rejected.append({"company": proposal["company"], "reason": proposal.get("error")})
            run.step("test", proposal["company"], "failed", proposal.get("error") or "watcher failed")
            continue
        company_problems = []
        kept = []
        for card in proposal["models"]:
            problems = check_card(card, source_text, others)
            if problems:
                company_problems.extend(problems)
            else:
                kept.append(card)
        if company_problems:
            rejected.append({"company": proposal["company"], "reason": "; ".join(company_problems)})
            run.step("test", proposal["company"], "failed", "; ".join(company_problems)[:500])
        else:
            accepted.extend(kept)
            run.step("test", proposal["company"], "ok", f"{len(kept)} cards match the source")
    if rejected:
        run.end("error", f"{len(rejected)} companies failed the check")
        return {"ok": False, "run_id": run.run_id, "accepted": accepted, "rejected": rejected}
    run.end("completed")
    return {"ok": True, "run_id": run.run_id, "accepted": accepted, "rejected": []}
