#!/usr/bin/env python3
"""Ask the question of a record again, with your own OpenRouter key (this costs money).

    OPENROUTER_API_KEY=... python ask.py records/<name>

Sends each AI its public prompt with the recorded settings and option order, lets two readers from
other companies note the pick (a third when they differ) and prints the counts per round.
"""

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from string import Template

from verify import NO_CHOICE, count, pick_from_readings, with_sides

URL = "https://openrouter.ai/api/v1/chat/completions"
ROOT = Path(__file__).resolve().parent


DIFFERS = (
    "This is not a replay: the paper abstracts are left out, no provider limits are sent, "
    "and models change and answer differently each time."
)


def call(model, prompt, settings, key):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}]}
    for name in ("temperature", "max_tokens", "seed"):
        if settings.get(name) is not None:
            body[name] = settings[name]
    if settings.get("reasoning") == "off":
        body["reasoning"] = {"enabled": False}
    elif settings.get("reasoning") in ("minimal", "low"):
        body["reasoning"] = {"effort": settings["reasoning"]}
    request = urllib.request.Request(
        URL,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=600) as reply:
        text = json.load(reply)["choices"][0]["message"]["content"]
    if not text or not text.strip():
        raise ValueError("empty answer")
    return text


def in_order(record, prompt, order):
    """The prompt with its choices, and the sides in the evidence, in the order this AI saw."""
    lines = prompt.split("\n")
    places = {
        o["id"]: i
        for o in record["options"]
        for i, line in enumerate(lines)
        if line.startswith(f"- {o['id']}: ")
    }
    if not order or set(order) != set(places):
        return prompt
    moved = [lines[places[option]] for option in order]
    for place, line in zip(sorted(places.values()), moved, strict=True):
        lines[place] = line
    return with_sides("\n".join(lines), order)


def read_pick(record, a, answer, key):
    raw = (ROOT / "src/solon/prompts/s3_pick.md").read_text(encoding="utf-8").split("---", 2)[2]
    labels = {o["id"]: o["label"] for o in record["options"]}
    order = a["options_in_order"] or list(labels)
    prompt = Template(raw.strip()).safe_substitute(
        question=record["wordings"][a["wording"]],
        options="\n".join(f"{o}: {labels[o]}" for o in order),
        answer=answer,
        quote_chars=200,
    )
    own = a["model_asked"].split("/")[0]
    readings = []
    for reader in [r for r in record["readers"] if r.split("/")[0] != own][:3]:
        text = call(reader, prompt, {"temperature": 0.0, "reasoning": "off"}, key)
        readings.append(json.loads(text[text.index("{") : text.rindex("}") + 1]))
        if len(readings) >= 2 and pick_from_readings(readings) != NO_CHOICE:
            break
    return pick_from_readings(readings)


def main(argv):
    key = os.environ.get("OPENROUTER_API_KEY")
    if len(argv) != 2 or not key:
        print(__doc__)
        return 2
    record = json.loads((Path(argv[1]) / "record.json").read_text(encoding="utf-8"))
    options = [o["id"] for o in record["options"]]
    print(DIFFERS)
    rows = []
    for a in record["answers"]:
        # A slot that failed for us has no recorded settings: borrow the same AI's other round.
        same = [x for x in record["answers"] if x["model_asked"] == a["model_asked"]]
        settings = next((x["settings"] for x in [a, *same] if x.get("settings")), {})
        prompt = in_order(record, record["prompts"]["public"][a["wording"]], a["options_in_order"])
        try:
            pick = read_pick(record, a, call(a["model_asked"], prompt, settings, key), key)
        except urllib.error.HTTPError as error:
            print(f"round {a['round']} {a['model_asked']}: failed (HTTP {error.code})")
            pick = "failed"
        except Exception as error:  # one model failing must not stop the others
            print(f"round {a['round']} {a['model_asked']}: failed ({type(error).__name__})")
            pick = "failed"
        else:
            print(f"round {a['round']} {a['model_asked']}: {pick}")
        rows.append({"round": a["round"], "pick": pick})
    for n in (1, 2):
        print(f"round {n}:", count(options, [r for r in rows if r["round"] == n]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
