"""Generate a self-contained incident timeline for a web browser."""

import argparse
from html import escape
from pathlib import Path

from replay import DEMO, align_events, load_events, wrong_pairs


def timeline(events, key):
    cards = []
    for event in sorted(events, key=lambda event: event[key]):
        time = escape(event[key].isoformat(sep=" ", timespec="seconds"))
        name = escape(event["event"])
        source = escape(event["source"])
        evidence = escape(event["evidence"])
        raw = escape(event["raw"])
        kind = " incident" if "known_order" in event else ""
        cards.append(f"""
        <details class="event{kind}">
          <summary><time>{time}</time><strong>{name}</strong><span>{source}</span></summary>
          <div class="evidence"><p>Source log · {evidence}</p><pre>{raw}</pre></div>
        </details>""")
    return "\n".join(cards)


def render(events, matches, offset, spread):
    offset_label = f"{offset:+g}s" if offset is not None else "Unavailable"
    spread_label = f"{spread:g}s" if spread is not None else "Unavailable"
    original = timeline(events, "time")
    adjusted = ""
    adjusted_control = ""
    status = "<p>Alignment uncertain. At least three unique shared requests are required.</p>"
    if offset is not None:
        adjusted = timeline(events, "adjusted")
        adjusted_control = '<label><input type="radio" name="view" value="adjusted"> Adjusted</label>'
        incident = [event for event in events if "known_order" in event]
        status = ""
        if len(incident) > 1:
            before = wrong_pairs(incident, "time")
            after = wrong_pairs(incident, "adjusted")
            status = f"<p>Incorrect or tied incident pairs · {before} original / {after} adjusted</p>"
    matched = "".join(f"<li>{escape(request)} <strong>{delta:+g}s</strong></li>"
                      for request, delta in matches.items())
    return TEMPLATE.format(
        offset=offset_label, spread=spread_label, count=len(matches),
        status=status, original=original, adjusted=adjusted,
        adjusted_control=adjusted_control, matched=matched or "<li>No shared requests</li>",
    )


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Incident Replay</title>
<style>
:root {{ color-scheme: dark; font: 16px system-ui, sans-serif; color: #edf2fb; background: #101521; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; }}
main {{ max-width: 960px; margin: auto; padding: clamp(20px, 5vw, 54px); }}
header {{ border-bottom: 1px solid #35425a; padding-bottom: 24px; }}
h1 {{ font-size: clamp(2.25rem, 7vw, 4.25rem); margin: 0; letter-spacing: -.055em; }}
h2, p {{ margin: .65rem 0; }}
header p, dt, time, .evidence p {{ color: #b8c6df; }}
dl {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(145px,1fr)); gap: 12px; }}
dl div, details {{ border: 1px solid #35425a; border-radius: 10px; background: #192133; }}
dl div {{ padding: 14px; }}
dd {{ font-size: 1.5rem; margin: .2rem 0 0; }}
fieldset {{ border: 0; padding: 0; margin: 22px 0 15px; }}
legend {{ font-weight: 700; margin-bottom: 10px; }}
label {{ display: inline-block; padding: 8px 14px; border: 1px solid #627390; border-radius: 8px; cursor: pointer; }}
label:has(:checked) {{ background: #a8f0e2; color: #102624; }}
details {{ margin-bottom: 9px; }}
summary {{ cursor: pointer; padding: 13px 15px; }}
summary strong, summary span {{ margin-left: 12px; }}
summary span {{ color: #a8f0e2; font-size: .85rem; }}
time, pre {{ font-family: ui-monospace, monospace; font-size: .85rem; }}
.incident {{ border-left: 4px solid #a8f0e2; }}
.evidence {{ padding: 0 15px 12px; }}
pre {{ white-space: pre-wrap; overflow-wrap: anywhere; }}
.matches {{ margin-top: 24px; }}
.matches li {{ margin: 6px 0; }}
</style>
</head>
<body><main>
<header><h1>Incident Replay</h1><p>Compare timestamps across proxy and app logs. Times shown include their UTC offset.</p></header>
<dl>
<div><dt>App offset vs. proxy</dt><dd>{offset}</dd></div>
<div><dt>Matched requests</dt><dd>{count}</dd></div>
<div><dt>Largest deviation</dt><dd>{spread}</dd></div>
</dl>
{status}
<fieldset><legend>Timeline</legend>
<label><input type="radio" name="view" value="original" checked> Original</label>
{adjusted_control}
</fieldset>
<section id="original" aria-label="Original timeline">{original}</section>
<section id="adjusted" aria-label="Adjusted timeline" hidden>{adjusted}</section>
<details class="matches"><summary>Matched request evidence</summary><ul>{matched}</ul></details>
</main>
<script>
const views = document.querySelectorAll('input[name="view"]');
function showTimeline() {{
  const active = document.querySelector('input[name="view"]:checked').value;
  document.getElementById('original').hidden = active !== 'original';
  document.getElementById('adjusted').hidden = active !== 'adjusted';
}}
views.forEach(view => view.addEventListener('change', showTimeline));
showTimeline();
</script>
</body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proxy", type=Path, default=DEMO / "proxy.jsonl")
    parser.add_argument("--app", type=Path, default=DEMO / "app.jsonl")
    parser.add_argument("--output", type=Path, default=Path("timeline.html"))
    args = parser.parse_args()
    try:
        proxy = load_events(args.proxy, "proxy")
        app = load_events(args.app, "app")
        result = align_events(proxy, app)
        args.output.write_text(render(*result), encoding="utf-8")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Open in your browser: {args.output.resolve()}")


if __name__ == "__main__":
    main()

