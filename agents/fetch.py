"""Fetch an official model page as text."""

import html
import re
import urllib.error
import urllib.request

UA = "ModelBoard/1.0 (catalog watcher; +https://saigundlapally.com)"


def fetch(url, timeout=20):
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            charset = response.headers.get_content_charset() or "utf-8"
            page = raw.decode(charset, "replace")
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise RuntimeError(f"Could not read {url}: {error}") from error
    text = re.sub(r"(?is)<script[^>]*>.*?</script>", " ", page)
    text = re.sub(r"(?is)<style[^>]*>.*?</style>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text)
    return text
