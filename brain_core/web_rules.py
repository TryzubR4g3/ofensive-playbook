"""Render the static detection directory and individual policy previews."""

import json
from html import escape

from .detections import ENGINES
from .web_markdown import render_code_block

BASE = "defensive/rules"
GUIDE = f"{BASE}/README.html"
APPLICATION_GUIDE = f"{BASE}/application-audit.html"
HOST_GUIDE = f"{BASE}/host-cases.html"
NOTICES = {
    "wazuh": "This preview shows one rule. The XML download includes "
             "the enclosing group and its other rules.",
    "elastic": "This preview formats one disabled detection for reading. "
               "The NDJSON download includes all rules in this policy.",
    "snort": "This alert requires Snort 3 and HTTP inspection.",
    "sigma": "Map the event fields to your SIEM before using this query.",
    "yara": "Review matches on isolated files before taking action.",
    "suricata": "Review the HTTP inspection point and local network ranges.",
}


def has_host_case(identifier: str, pages: dict) -> bool:
    """Match explicit inline IDs or the first group of a policy UUID."""
    guide = pages.get(HOST_GUIDE, {}).get("text", "")
    short_id = identifier.partition("-")[0]
    return f"`{short_id}`" in guide


def preview(page: dict) -> str:
    """Distinguish a single declaration from its original policy file."""
    engine = page["engine"]
    code = page["code"]
    language = ENGINES[engine][0]
    if engine == "elastic":
        code = json.dumps(json.loads(code), indent=2, ensure_ascii=False)
        language = "JSON preview"
    notice = NOTICES[engine]
    if page["mode"] == "drop":
        notice = ("Optional inline blocking policy. Test the alert policy "
                  "and check for legitimate traffic before deployment.")
    raw = escape(page["source"].rsplit("/", 1)[-1])
    guide = ('<a href="../README.html">Review guide</a>'
             if page["guide"] else "")
    if page.get("application_guide"):
        guide += '<a href="../application-audit.html">Case evidence</a>'
    if page.get("host_guide"):
        guide += '<a href="../host-cases.html">HTB and TryHackMe cases</a>'
    return f"""<div class="rule-meta">
<span>{escape(page["platform"])}</span>
<span class="mode {page["mode"]}">{escape(page["mode"])}</span>
<code>{escape(page["id"])}</code></div>
<h1>{escape(page["title"])}</h1>
<p>{notice}</p>
<nav class="quick" aria-label="Policy files">
<a download href="{raw}">Download {raw} ↓</a>{guide}
<a href="../index.html">All detections</a></nav>
{render_code_block(code, language)}"""


def directory(directory: str, pages: dict, prefix: str) -> str:
    """Build filter links that work offline without JavaScript."""
    active = "" if directory == BASE else directory.split("/")[-1]
    rules = [(url, item) for url, item in pages.items()
             if item["type"] == "rule"]
    tabs = []
    for key in ["", *ENGINES]:
        count = sum(not key or item["engine"] == key for _, item in rules)
        if not count:
            continue
        label = ENGINES[key][0] if key else "All"
        path = f"{key}/" if key else ""
        current = ' aria-current="page"' if key == active else ""
        tabs.append(
            f'<a href="{prefix}{BASE}/{path}index.html"{current}>'
            f'{label} <small>{count}</small></a>'
        )
    rows = []
    for url, item in rules:
        if active and item["engine"] != active:
            continue
        rows.append(
            f'<li><a href="{prefix}{escape(url)}">'
            f'<span>{escape(item["platform"])}</span>'
            f'<div><strong>{escape(item["title"])}</strong>'
            f'<code>{escape(item["id"])}</code></div>'
            f'<span class="mode {item["mode"]}">{item["mode"]}</span>'
            '</a></li>'
        )
    guide = (f'<a href="{prefix}{GUIDE}">Review guide →</a>'
             if GUIDE in pages else "")
    if APPLICATION_GUIDE in pages:
        guide += (f'<a href="{prefix}{APPLICATION_GUIDE}">'
                  'Application cases →</a>')
    if HOST_GUIDE in pages:
        guide += (f'<a href="{prefix}{HOST_GUIDE}">'
                  'HTB and TryHackMe cases →</a>')
    return f"""<div class="library-head"><h1>Detection rules</h1>
<nav class="quick" aria-label="Detection guides">{guide}</nav></div>
<nav class="engines" aria-label="Filter by engine">{"".join(tabs)}</nav>
<ul class="rule-list">{"".join(rows)}</ul>"""
