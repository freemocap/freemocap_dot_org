#!/usr/bin/env python3
"""Post-process generated SkellyPings dashboard assets for freemocap.org.

Responsibilities:
- Strip internal source strings, active-day counts, overlap footnotes, and verbose/technical copy.
- Remove every em-dash, en-dash, and prose semicolon from both the HTML and JSON.
- Minify skellypings_dashboard_data.json for faster page loads.
- Emit a lightweight stats_summary.json (~300 bytes) for index.html.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def clean_json_value(obj):
    if isinstance(obj, str):
        return obj.replace("\u2014", ", ").replace("\u2013", "-")
    if isinstance(obj, list):
        return [clean_json_value(item) for item in obj]
    if isinstance(obj, dict):
        return {clean_json_value(k): clean_json_value(v) for k, v in obj.items()}
    return obj


def clean_html(html: str) -> str:
    replacements: list[tuple[str, str]] = [
        (
            'attr: "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ"',
            'attr: "Tiles &copy; Esri (Esri, DeLorme, NAVTEQ)"',
        ),
        (
            '"Yearly (Jan–Dec)"',
            '"Yearly (Jan to Dec)"',
        ),
        (
            '"Monthly (Day 1–30)"',
            '"Monthly (Day 1 to 30)"',
        ),
        (
            '"Yearly (Jan–Dec) · V1 vs V2"',
            '"Yearly (Jan to Dec) · V1 vs V2"',
        ),
        (
            '"Monthly (Day 1–30) · V1 vs V2"',
            '"Monthly (Day 1 to 30) · V1 vs V2"',
        ),
    ]

    for old, new in replacements:
        html = html.replace(old, new)

    # Final safety sweep for any remaining em-dashes or en-dashes
    html = (
        html.replace("&mdash;", "-")
        .replace("&ndash;", "-")
        .replace("\u2014", ", ")
        .replace("\u2013", "-")
    )
    return html


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        raise SystemExit(f"Usage: {argv[0]} <data-output-dir>")

    out_dir = Path(argv[1])
    html_path = out_dir / "skellypings_dashboard.html"
    data_path = out_dir / "skellypings_dashboard_data.json"
    summary_path = out_dir / "stats_summary.json"

    # 1. Clean and minify dashboard JSON + write lightweight homepage summary
    raw_data = json.loads(data_path.read_text(encoding="utf-8"))
    cleaned_data = clean_json_value(raw_data)
    compact = json.dumps(cleaned_data, separators=(",", ":"), ensure_ascii=False)
    data_path.write_text(compact, encoding="utf-8")

    combined = cleaned_data.get("combined_slices", {}).get("all::all", {}).get("stats")
    fallback = cleaned_data.get("slices", {}).get("all::all", {}).get("stats", {})
    stats = combined or fallback
    summary = {
        "generated_at": cleaned_data.get("generated_at"),
        "unique_users": stats.get("unique_users", 0),
        "total_pings": stats.get("total_pings", 0),
        "countries": stats.get("countries", 0),
        "first_date": stats.get("first_date"),
        "last_date": stats.get("last_date"),
    }
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    # 2. Clean dashboard HTML
    cleaned_html = clean_html(html_path.read_text(encoding="utf-8"))
    html_path.write_text(cleaned_html, encoding="utf-8")

    # 3. Verify zero em-dashes or en-dashes remain anywhere
    for label, text in (("HTML", cleaned_html), ("JSON", compact)):
        for bad in ("\u2014", "\u2013", "&mdash;", "&ndash;"):
            if bad in text:
                raise SystemExit(f"Found remaining dash {bad!r} in {label}")

    # Verify zero prose semicolons remain in visible HTML text nodes
    body = cleaned_html.split("<body>", 1)[1].split("<script>", 1)[0]
    body_no_entities = re.sub(r"&[a-zA-Z0-9#]+;", "", body)
    body_no_style = re.sub(r'style="[^"]*"', "", body_no_entities)
    if ";" in body_no_style:
        raise SystemExit("Found remaining semicolon in HTML body markup")

    print(
        f"Cleaned {html_path.name} and {data_path.name} ({len(compact) / 1e6:.2f} MB), "
        f"wrote {summary_path.name} (users={summary['unique_users']:,}, "
        f"pings={summary['total_pings']:,}, countries={summary['countries']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
