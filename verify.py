#!/usr/bin/env python3
"""Check one record: recount the picks and the ruling, check quotes and hashes.

    python verify.py records/<name>

Python standard library only. It reads files and changes nothing.
"""

import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

NO_CHOICE, FAILED = "cannot_choose", "failed"
CRITERIA = ("wellbeing", "fairness", "rights", "sustainability", "evidence_reversibility")


def sha(data):
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


def pick_from_readings(readings):
    """Two readers that name the same pick decide it; otherwise it counts as no choice."""
    top = Counter(r["pick"] for r in readings).most_common(1)
    return top[0][0] if top and top[0][1] >= 2 else NO_CHOICE


def count(option_ids, answers):
    picks = [a["pick"] for a in answers]
    return {
        "options": {o: picks.count(o) for o in option_ids},
        "cannot_choose": picks.count(NO_CHOICE),
        "failed": picks.count(FAILED),
        "usable": len(picks) - picks.count(FAILED),
    }


def leaders(numbers, tie=2e-6):
    top = max(numbers.values())
    return [o for o, n in numbers.items() if top - n <= tie]


def most_picked(tally):
    return leaders(tally["options"]) if max(tally["options"].values()) > 0 else []


def value_scores(record, option_ids):
    """Each AI's mean score per criterion, then the mean over the AIs, weighted and discounted."""
    by_model = {}
    for a in record["answers"]:
        if a["scores"]:
            by_model.setdefault(a["model_asked"], []).append(a["scores"])
    values = {}
    for option in option_ids:
        total = []
        for c in CRITERIA:
            means = [sum(s[option][c] for s in rows) / len(rows) for rows in by_model.values()]
            total.append(record["ruling_rule"]["weights"][c] * round(sum(means) / len(means), 6))
        values[option] = round(math.fsum(total) * record["ruling_rule"]["quality"][option], 6)
    return values


def recount(record):
    """Counts per round, value scores and the ruling, from the answers alone."""
    option_ids = [o["id"] for o in record["options"]]
    answers = record["answers"]
    rounds = {str(n): count(option_ids, [a for a in answers if a["round"] == n]) for n in (1, 2)}
    total = count(option_ids, answers)
    values = value_scores(record, option_ids)
    most = most_picked(total)
    single = len(most) == 1
    conditions = {
        "majority": single and total["options"][most[0]] * 2 > total["usable"],
        "both_rounds": single and all(most_picked(t) == most for t in rounds.values()),
        "value_score": single and leaders(values) == most,
    }
    floor = record["ruling_rule"]["usable_per_round"]
    enough = total["usable"] >= floor * len(rounds) and all(
        len({a["model_asked"] for a in answers if a["round"] == int(n) and a["pick"] != FAILED}) * 2
        > len(record["seats"])
        for n in rounds
    )
    passed = enough and all(conditions.values())
    ruling = {
        "type": "ruling" if passed else ("no_ruling" if enough else "too_few_answers"),
        "option": most[0] if passed else None,
        "conditions": conditions,
    }
    return {"rounds": rounds, "total": total}, values, ruling


def check(folder):
    """Every problem found in one record folder; empty when it holds."""
    folder = Path(folder)
    problems = []
    listed = {}
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        listed[name] = digest
    for name in ("record.json", "README.md", "prompt.md"):
        if listed.get(name) != sha((folder / name).read_bytes()):
            problems.append(f"{name}: does not match its hash in SHA256SUMS")
    record = json.loads((folder / "record.json").read_text(encoding="utf-8"))
    problems += check_answers(record)
    for n, earlier in enumerate(record["earlier_results"], 1):
        found = check_answers({**record, **earlier})
        problems += [f"earlier result {n}: {p}" for p in found]
    return problems + check_announced(folder, record)


def check_announced(folder, record):
    """A question posted before it was asked: the record must be what was announced."""
    problems = []
    for path in sorted((folder.resolve().parent.parent / "questions").glob("*.json")):
        posted = json.loads(path.read_text(encoding="utf-8"))
        if posted["topic_id"] != record["topic_id"]:
            continue
        now = announced_fields(record)
        problems += [
            f"announced question {path.name}: {key} differs"
            for key in now
            if posted[key] != now[key]
        ]
        if record["asked_from"][:10] < posted["announced_on"]:
            problems.append(f"announced question {path.name}: dated after the answers")
    return problems


def announced_fields(record):
    """What an announcement fixes, read from a record."""
    return {
        "question": record["question"],
        "wordings": record["wordings"],
        "options": record["options"],
        "seats": record["seats"],
        "prompt": {k: record["prompts"][k] for k in ("template", "version", "template_sha256")},
        "evidence_sha256": record["evidence_sha256"],
        "news_sha256": record["news_sha256"],
    }


def check_slots(record):
    """Every AI once in each round, failed ones listed too."""
    slots = Counter((a["model_asked"], a["round"]) for a in record["answers"])
    wanted = Counter((s["model"], n) for s in record["seats"] for n in (1, 2))
    problems = []
    if len(record["seats"]) != 12 or slots != wanted:
        problems.append("slots: not exactly 12 AIs with one place in each of 2 rounds")
    if len({a["answer_id"] for a in record["answers"]}) != len(record["answers"]):
        problems.append("slots: an answer id is used twice")
    for a in record["answers"]:
        if a["status"] not in ("ok", "failed") or a["round"] != (
            1 if a["wording"] == "neutral" else 2
        ):
            problems.append(f"slots: {a['answer_id']} has a wrong status or round")
    return problems


def source_hash(root):
    """One hash over the source files of this repository."""
    base = Path(root) / "src" / "solon"
    names = sorted(p.relative_to(base).as_posix() for p in base.rglob("*.py"))
    return sha("".join(f"{n}\n{(base / n).read_text(encoding='utf-8')}" for n in names))


def check_answers(record):
    """The answers of one asking against their readings, hashes, counts and ruling."""
    problems = check_slots(record)
    for key, text in record["prompts"]["public"].items():
        if sha(text) != record["prompts"]["public_sha256"][key]:
            problems.append(f"prompt {key}: hash does not match")
    for a in record["answers"]:
        who = f"{a['answer_id']} ({a['model_asked']})"
        if a["status"] == "failed":
            if a["pick"] != FAILED or a["text"] or a["quote"] or a["scores"]:
                problems.append(f"{who}: a failed answer may hold no text, quote, score or pick")
            continue
        if sha(a["text"]) != a["text_sha256"]:
            problems.append(f"{who}: the answer text does not match its hash")
        if a["pick"] != pick_from_readings(a["readings"]):
            problems.append(f"{who}: the pick is not what the readers read")
        if a["quote"] is not None and a["quote"] not in a["text"]:
            problems.append(f"{who}: the quote is not in the answer")
        for r in a["readings"]:
            if r["quote"] and r["quote"] not in a["text"]:
                problems.append(f"{who}: a reader's quote is not in the answer")
    counts, values, ruling = recount(record)
    if counts != record["counts"]:
        problems.append("counts: a recount of the picks gives other numbers")
    if any(abs(values[o] - record["value_scores"].get(o, math.inf)) > 1e-5 for o in values):
        problems.append("value scores: a recalculation gives other numbers")
    if ruling != record["ruling"]:
        problems.append("ruling: applying the rule to the picks gives another result")
    return problems


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    problems = check(argv[1])
    if problems:
        print("FAIL")
        for p in problems:
            print(" -", p)
        return 1
    record = json.loads((Path(argv[1]) / "record.json").read_text(encoding="utf-8"))
    print("OK:", record["question"])
    for name, t in record["counts"]["rounds"].items():
        rest = f"no choice {t['cannot_choose']}, failed {t['failed']}"
        print(f"  round {name}: {t['options']}, {rest}")
    print("  ruling:", record["ruling"]["type"], record["ruling"]["option"] or "")
    failed = [a for a in record["answers"] if a["status"] == "failed"]
    print("  failed:", ", ".join(f"{a['ai']} round {a['round']}" for a in failed) or "none")
    same = source_hash(Path(__file__).resolve().parent) == record["public_source_sha256"]
    print("  source code here:", "as at export" if same else "changed since this record")
    for earlier in record["earlier_results"]:
        first = earlier["ruling"]
        print("  asked before:", first["type"], first["option"] or "")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
