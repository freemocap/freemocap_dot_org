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
        # Header metadata: drop internal Firestore source string
        (
            '`Source: ${DATA.source || "skellypings"} · Generated: ${gen}`',
            '`Updated ${gen}`',
        ),
        (
            "Loading telemetry summary…",
            "Loading stats...",
        ),
        # Date range: drop active days count and em-dash fallback
        (
            "`${st.first_date} to ${st.last_date} (${fmtInt(st.active_days)} active days)`",
            "`${st.first_date} to ${st.last_date}`",
        ),
        (
            '`V1: ${s1.first_date} to ${s1.last_date} · V2: ${s2.first_date || "—"} to ${s2.last_date || "—"}`',
            '`V1: ${s1.first_date} to ${s1.last_date} · V2: ${s2.first_date || "--"} to ${s2.last_date || "--"}`',
        ),
        (
            '"No events in selected slice"',
            '"No data for this filter"',
        ),
        # Hero card subtitles: drop overlap discount note, redundant "Total app opens (V1 + V2)", and em-dash
        (
            "`Est. combined V1 + V2 (${overlapPct}% IP overlap discounted; -${fmtInt(st.v2_users_discounted || 0)} V2)`",
            '"Est. combined V1 + V2"',
        ),
        (
            '"Total app opens (V1 + V2)"',
            '""',
        ),
        (
            '"V1 (IP-based) / V2 (UUID-based) — independent"',
            '"V1 (IP-based) / V2 (UUID-based)"',
        ),
        (
            '"V1 pings / V2 app_opened pings"',
            '"V1 / V2 app opens"',
        ),
        (
            ': (currentEra === "v1" ? "V1 total pings" : "V2 app_opened pings");',
            ': (currentEra === "v1" ? "V1 pings" : "V2 app opens");',
        ),
        # Map copy: cyan / gray instead of bright cyan / muted slate, and no semicolons or em-dashes
        (
            "`Showing ${fmtInt(n2)} V2 points (bright cyan, foreground) & ${fmtInt(n1)} V1 points (muted slate, legacy)`",
            "`Showing ${fmtInt(n2)} V2 points (cyan) and ${fmtInt(n1)} V1 points (gray, legacy)`",
        ),
        (
            "Approximate user locations (IP geolocated; raw IPs discarded)",
            "Approximate user locations (IP geolocated, raw IPs discarded)",
        ),
        (
            "(approximate IP geolocation; raw IPs discarded)",
            "(approximate IP geolocation, raw IPs discarded)",
        ),
        (
            '"Leaflet unavailable offline — open with internet access to render map tiles."',
            '"Map unavailable offline. Open with internet access to render map tiles."',
        ),
        (
            'attr: "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ"',
            'attr: "Tiles &copy; Esri (Esri, DeLorme, NAVTEQ)"',
        ),
        # Chart subtitles & labels: trim technical jargon and dashes
        (
            "Running total of unique anonymous user IDs",
            "Cumulative unique users",
        ),
        (
            "Running total of all telemetry pings",
            "Cumulative app opens",
        ),
        (
            "Event breakdown across instrumented telemetry hooks",
            "Breakdown by app and event type",
        ),
        (
            "Deduplicated per unique user from latest app_opened specs",
            "One entry per user",
        ),
        (
            "`Deduplicated per user (${fmtInt(hw.users_with_specs)} users reported hardware specs)`",
            "`${fmtInt(hw.users_with_specs)} users with hardware specs`",
        ),
        (
            'name: "V2 Pings (app_opened)"',
            'name: "V2 Pings"',
        ),
        (
            "`All ${fmtInt(allNames.length)} countries — V1 (IP-based) and V2 (UUID-based) shown side by side`",
            "`All ${fmtInt(allNames.length)} countries (V1 and V2 side by side)`",
        ),
        (
            '"No geographic data available in this slice yet."',
            '"No geographic data available yet."',
        ),
        # Animation date placeholder and polar labels
        (
            '<span id="anim-date" class="anim-date">&mdash;</span>',
            '<span id="anim-date" class="anim-date">--</span>',
        ),
        (
            'document.getElementById("anim-date").textContent = "—";',
            'document.getElementById("anim-date").textContent = "--";',
        ),
        (
            'prevDate !== "—"',
            'prevDate !== "--"',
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
        # Methodology note: concise, plain English, zero dashes or semicolons
        (
            'const v1Note = DATA.has_v1\n'
            '          ? ` <strong>Compare V1 &amp; V2 mode</strong> plots legacy V1 (IP-based, 2022–2026) and V2 SkellyPings (UUID-based <code>${primaryEvt}</code>, 2026–present) as independent series, each counting from zero — they are never summed together.`\n'
            '          : "";\n'
            '        document.getElementById("methodology-note").innerHTML =\n'
            '          `<strong>Privacy &amp; Methodology:</strong> V2 metrics are keyed to <code>${primaryEvt}</code> pings so multi-event telemetry stays apples-to-apples with V1 (all instrumented events remain visible in the Event Types chart). ` +\n'
            '          `Each V2 user is identified by a persistent anonymous UUID (<code>telemetry_uid</code>); raw IPs are never stored. ` +\n'
            '          `<strong>Verified</strong> events come from HMAC-signed release builds; <strong>Unverified</strong> events come from local/from-source builds.${v1Note} ` +\n'
            '          `Excluded: ${fmtInt(ex.system_events || 0)} server system events, ` +\n'
            '          `${fmtInt(ex.test_app_events || 0)} test-app events, and ${fmtInt(ex.missing_timestamp || 0)} events without valid timestamps.`;',
            'const v1Note = DATA.has_v1\n'
            '          ? ` <strong>Compare V1 &amp; V2</strong> plots legacy V1 (IP-based, 2022 to 2026) and V2 (anonymous ID, 2026 to present) as separate series.`\n'
            '          : "";\n'
            '        document.getElementById("methodology-note").innerHTML =\n'
            '          `<strong>Privacy &amp; Methodology:</strong> Each V2 user is counted by a random anonymous ID, and raw IPs are never stored. ` +\n'
            '          `<strong>Verified</strong> pings come from signed release builds. <strong>Unverified</strong> pings come from local or source builds.${v1Note}`;',
        ),
        # Clean up comments containing em-dashes or bright cyan / muted slate
        (
            "/* Tab 2: Growth Animation — compact single-viewport cockpit */",
            "/* Tab 2: Growth Animation */",
        ),
        (
            "// 5. Return frequency scatter (log-log — V2 bright foreground, V1 muted background)",
            "// 5. Return frequency scatter (log-log)",
        ),
        (
            "// 6. User Tiers (V2 bright cyan, V1 muted slate)",
            "// 6. User Tiers (V2 cyan, V1 gray)",
        ),
        (
            "// 9b. Countries (all countries — grouped V1 vs V2 in compare mode!)",
            "// 9b. Countries (grouped V1 vs V2 in compare mode)",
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
