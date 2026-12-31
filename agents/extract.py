"""Pull model fields from official page text. Missing fields stay unknown."""

import re


def _occurrences(text, needle):
    found = []
    start = 0
    lower = text.lower()
    key = needle.lower()
    while True:
        idx = lower.find(key, start)
        if idx < 0:
            return found
        found.append(idx)
        start = idx + len(key)


def section_for(text, spec, others):
    """Pick the occurrence that sits next to specs, not a nav mention."""
    keys = [spec["name"], spec["api_id"]]
    hits = []
    for key in keys:
        hits.extend(_occurrences(text, key))
    if not hits:
        return ""
    stop_names = [n for n in others if n.lower() not in {spec["name"].lower(), spec["api_id"].lower()}]

    def window(idx):
        end = min(len(text), idx + 1800)
        for name in stop_names:
            nxt = text.lower().find(name.lower(), idx + len(spec["name"]))
            if nxt != -1:
                end = min(end, nxt)
        nxt_heading = re.search(r"\b(?:Claude|GPT-|Gemini|Grok) [A-Z0-9]", text[idx + len(spec["name"]):end])
        if nxt_heading:
            end = min(end, idx + len(spec["name"]) + nxt_heading.start())
        return text[idx:end]

    def score(chunk):
        value = 0
        lower = chunk.lower()
        if spec["api_id"].lower() in lower:
            value += 3
        if re.search(r"\$\d", chunk):
            value += 4
        if re.search(r"context|tokens", lower):
            value += 2
        if re.search(r"input|output|/ mtok|1m tokens", lower):
            value += 2
        return value

    best = max((window(idx) for idx in hits), key=score)
    return best if score(best) else window(hits[0])


def _price_pair(chunk):
    patterns = [
        r"Input price\s*\$([0-9]+(?:\.[0-9]+)?).{0,40}Output price\s*\$([0-9]+(?:\.[0-9]+)?)",
        r"In\s*\$([0-9]+(?:\.[0-9]+)?)\s*Out\s*\$([0-9]+(?:\.[0-9]+)?)",
        r"Input\s*\$([0-9]+(?:\.[0-9]+)?)\s*/\s*1M tokens\s*Output\s*\$([0-9]+(?:\.[0-9]+)?)",
        r"\$([0-9]+(?:\.[0-9]+)?)\s*/\s*MTok\s*\$([0-9]+(?:\.[0-9]+)?)\s*/\s*MTok",
        r"Input price.{0,80}\$([0-9]+(?:\.[0-9]+)?).{0,80}Output price.{0,80}\$([0-9]+(?:\.[0-9]+)?)",
        r"From \$([0-9]+(?:\.[0-9]+)?)\s*/\s*MTok\s*From \$([0-9]+(?:\.[0-9]+)?)",
        r"Input price\s*\$([0-9]+(?:\.[0-9]+)?)",
    ]
    # The last pattern is input-only; handle output separately below.
    for pattern in patterns[:-1]:
        match = re.search(pattern, chunk, re.I | re.S)
        if match:
            return float(match.group(1)), float(match.group(2))
    inp = re.search(r"Input price\s*\$([0-9]+(?:\.[0-9]+)?)", chunk, re.I)
    out = re.search(r"Output price(?: \(including thinking tokens\))?\s*\$([0-9]+(?:\.[0-9]+)?)", chunk, re.I)
    if inp and out:
        return float(inp.group(1)), float(out.group(1))
    paid = re.search(r"Paid Tier, per 1M tokens in USD.{0,200}Input price.{0,80}\$([0-9]+(?:\.[0-9]+)?).{0,120}Output price.{0,80}\$([0-9]+(?:\.[0-9]+)?)", chunk, re.I | re.S)
    if paid:
        return float(paid.group(1)), float(paid.group(2))
    return None, None


def _context(chunk):
    match = re.search(r"Context(?: window)?\s*(\d+(?:\.\d+)?)\s*([MKmk])", chunk)
    if match:
        return f"{match.group(1)}{match.group(2).upper()}"
    match = re.search(r"(\d+(?:\.\d+)?)\s*([MKmk])\s*tokens", chunk)
    if match:
        return f"{match.group(1)}{match.group(2).upper()}"
    match = re.search(r"(\d{1,3}(?:,\d{3}){2,})", chunk)
    if match:
        tokens = int(match.group(1).replace(",", ""))
        if tokens >= 100000:
            return f"{tokens / 1_000_000:g}M"
    return None


def _max_output(chunk):
    match = re.search(r"Max(?:imum)? output\s*(\d+)\s*K", chunk, re.I)
    if match:
        return f"{match.group(1)}K"
    match = re.search(r"Max output\s*\*?\*?(\d+)\s*K", chunk, re.I)
    if match:
        return f"{match.group(1)}K"
    match = re.search(r"Max output[^\d]{0,12}(\d+)\s*K", chunk, re.I)
    if match:
        return f"{match.group(1)}K"
    match = re.search(r"(\d+)\s*K\s*tokens", chunk, re.I)
    if match and int(match.group(1)) <= 256:
        return f"{match.group(1)}K"
    return None


def extract_model(text, spec, company, source_url, others):
    chunk = section_for(text, spec, others)
    found = bool(chunk)
    lower = chunk.lower()
    modalities = []
    if found:
        modalities.append("text")
        if re.search(r"\bimage\b|\bvision\b", lower):
            modalities.append("image")
        if re.search(r"\baudio\b|\bvoice\b", lower):
            modalities.append("audio")
        if re.search(r"\bvideo\b", lower):
            modalities.append("video")
    inp, out = _price_pair(chunk) if found else (None, None)
    tools = True if found and re.search(r"tool|function calling|functions", chunk, re.I) else None
    reasoning = True if found and re.search(r"reason", chunk, re.I) else None
    return {
        "id": f"{company['id']}/{spec['api_id']}",
        "company": company["name"],
        "company_id": company["id"],
        "name": spec["name"],
        "family": spec["family"],
        "api_id": spec["api_id"],
        "best_for": spec["best_for"],
        "context": _context(chunk) if found else None,
        "max_output": _max_output(chunk) if found else None,
        "input_price": inp,
        "output_price": out,
        "modalities": modalities or None,
        "tools": tools,
        "reasoning": reasoning,
        "source_url": source_url,
        "found_on_page": found,
        "source_excerpt": chunk[:500],
    }


def _merge(base, extra):
    merged = dict(base)
    for key in ("context", "max_output", "input_price", "output_price", "tools", "reasoning"):
        if merged.get(key) in (None, "", []) and extra.get(key) not in (None, "", []):
            merged[key] = extra[key]
    if extra.get("modalities"):
        seen = []
        for item in (merged.get("modalities") or []) + extra["modalities"]:
            if item not in seen:
                seen.append(item)
        merged["modalities"] = seen
    if extra.get("found_on_page"):
        merged["found_on_page"] = True
        if extra.get("source_excerpt") and (not merged.get("input_price") or extra.get("input_price")):
            if extra.get("input_price") is not None:
                merged["source_url"] = extra["source_url"]
                merged["source_excerpt"] = extra["source_excerpt"]
    return merged


def extract_company(pages, company):
    others = [m["name"] for m in company["models"]] + [m["api_id"] for m in company["models"]]
    models = []
    for spec in company["models"]:
        card = None
        for page in pages:
            extracted = extract_model(page["text"], spec, company, page["url"], others)
            card = extracted if card is None else _merge(card, extracted)
        models.append(card)
    return models
