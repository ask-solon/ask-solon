#!/usr/bin/env python3
"""Check one record: recount the picks and the ruling, check quotes and hashes.

    python verify.py records/<name>

Python standard library only. It reads files and changes nothing.
"""

import hashlib
import json
import math
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

NO_CHOICE, FAILED = "cannot_choose", "failed"
CRITERIA = ("wellbeing", "fairness", "rights", "sustainability", "evidence_reversibility")


ACTIVITY = "https://github.com/ask-solon/ask-solon/activity"
ARCHIVE = r"https://web\.archive\.org/web/\d{14}/https://github\.com/ask-solon/ask-solon/\S+"
# The only records of questions that were asked without being posted first, by name and topic.
NOT_ANNOUNCED = {
    "2026-12-23-petrol-cars": "20261223-should-sales-of-new-petrol-cars-end-in-2-e21e",
    "2026-12-23-basic-income": "20261223-should-every-adult-get-a-basic-income-fr-a84c",
    "2026-12-23-under-16s": "20261223-should-social-media-be-banned-for-under-098c",
}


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
    return problems + check_unchanged(folder) + check_announced(folder, record)


def git(root, *args):
    try:
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    except OSError:
        return None
    return done.stdout.strip() if done.returncode == 0 else None


SIDES, GAPS = "ARGUMENTS OF EACH SIDE", "EVIDENCE GAPS"


def with_sides(text, order):
    """The text with everything after the studies that names a side (the grades, the arguments, the
    gaps) in the order of the choices, as each AI gets it (records with arguments, since
    2026-12-24). The studies, the cases and the news are the same for all."""

    def sort(first, last, side):
        def place(line):
            named = side(line)
            return order.index(named) if named in order else len(order)

        lines[first:last] = sorted(lines[first:last], key=place)

    lines = text.split("\n")
    if SIDES not in lines:
        return text
    head = len(lines) - 1 - lines[::-1].index(SIDES)  # the last one: a study stands above it
    title, mark, grades = lines[head - 2].partition("(GRADE): ")
    each = sorted(
        grades.split("; "),
        key=lambda g: order.index(g.split(" ")[0]) if g.split(" ")[0] in order else len(order),
    )
    lines[head - 2] = title + mark + "; ".join(each)
    end = next(n for n in range(head + 2, len(lines)) if not lines[n].startswith("["))
    sort(head + 2, end, lambda x: x.partition(" | ")[2].partition(" | ")[0].removeprefix("for "))
    if lines[end + 1 : end + 2] == [GAPS]:
        rest = range(end + 2, len(lines))
        stop = next((n for n in rest if not lines[n].startswith("- ")), len(lines))
        sort(end + 2, stop, lambda x: x.partition(" for ")[2].partition(": ")[0])
    return "\n".join(lines)


def same_order(text):
    """The sent text with its choices sorted, and its sides with them: only that order differs
    between calls."""
    lines = text.split("\n")
    if "Options:" not in lines:
        return lines
    start = len(lines) - lines[::-1].index("Options:")
    end = next((i for i in range(start, len(lines)) if not lines[i].startswith("- ")), len(lines))
    choices = sorted(lines[start:end])
    ids = [c.removeprefix("- ").split(": ")[0] for c in choices]
    return with_sides("\n".join(lines[:start] + choices + lines[end:]), ids).split("\n")


def compare(record, posted):
    """What differs between a record and what was posted before it was asked."""
    now = announced_fields(record) | {
        k: record[k] for k in ("topic_id", "ruling_rule", "readers")
    }
    wrong = [f"{key} differs" for key in now if posted.get(key) != now[key]]
    news = posted.get("news")
    text = json.dumps(news, sort_keys=True, ensure_ascii=False)
    if (sha(text) if news else None) != record["news_sha256"]:
        wrong.append("news sheet differs")
    wanted = posted.get("prompts") or {}
    for asking in [record, *record["earlier_results"]]:
        sent = asking["prompts"]["public"]
        if set(sent) != set(wanted):
            wrong.append("the wordings that were sent differ")
        wrong += [
            f"the text sent for wording {key} differs"
            for key in sent
            if key in wanted and same_order(sent[key]) != same_order(wanted[key])
        ]
    return wrong


def first_asked(record):
    """The earliest moment any AI was asked, over every asking in the record."""
    askings = [record, *record.get("earlier_results", [])]
    stamps = [a.get("asked_at") for x in askings for a in x.get("answers", [])]
    stamps += [x["asked_from"] for x in askings]
    return min((s for s in stamps if s), key=datetime.fromisoformat)


def times(root, name, asked_from):
    """``(sentence, problems)``: when the announcement was committed and the asking began."""
    files = [f"questions/{name}/{f}" for f in ("announcement.json", "README.md", "SHA256SUMS")]
    shallow = git(root, "rev-parse", "--is-shallow-repository")
    if shallow != "false":
        why = "a shallow clone" if shallow == "true" else "no git history here"
        return f"commit time unknown ({why}); asking began {asked_from}", []
    added = git(root, "log", "--diff-filter=A", "--format=%cI", "--", files[0])
    if not added:
        return "", [f"announcement {name}: not committed"]
    first = added.split("\n")[-1]
    problems = []
    commits = git(root, "log", "--format=%H", "--", *files)
    if len(commits.split()) > 1 or git(root, "status", "--porcelain", "--", *files):
        problems.append(f"announcement {name}: changed after it was posted")
    if datetime.fromisoformat(first) > datetime.fromisoformat(asked_from):
        problems.append(f"announcement {name}: committed after the asking began")
    return f"committed {first} (by our own clock); asking began {asked_from}", problems


def check_unchanged(folder):
    """A published file is one commit; a later edit shows in the history."""
    problems = []
    for name in ("record.json", "README.md", "prompt.md"):
        commits = git(folder, "log", "--format=%H", "--", name) or ""
        edited = git(folder, "diff", "--name-only", "HEAD", "--", name)
        if len(commits.split()) > 1 or (commits and edited):
            problems.append(f"{name}: changed after it was published")
    return problems


def archive_of(path):
    file = path / "archive.txt"
    return file.read_text(encoding="utf-8").strip() if file.exists() else None


def check_announced(folder, record):
    """Every record but the three first ones was posted first and is what was posted."""
    folder = folder.resolve()
    root = folder.parent.parent
    problems = [
        "asked_from: later than the first answer"
        for x in [record, *record.get("earlier_results", [])]
        if x.get("answers")
        and datetime.fromisoformat(x["asked_from"])
        > datetime.fromisoformat(first_asked(x | {"earlier_results": []}))
    ]
    name = record.get("announcement")
    if not name:
        exempt = folder.name in NOT_ANNOUNCED and NOT_ANNOUNCED[folder.name]
        if not exempt or exempt != record.get("topic_id"):
            problems.append("announcement: this question was not posted before it was asked")
        return problems
    path = root / "questions" / name
    if not (path / "announcement.json").is_file():
        return [*problems, f"announcement {name}: missing"]
    for line in (path / "SHA256SUMS").read_text().splitlines():
        digest, file = line.split("  ", 1)
        if sha((path / file).read_bytes()) != digest:
            problems.append(f"announcement {name}: {file} does not match its hash")
    posted = json.loads((path / "announcement.json").read_text(encoding="utf-8"))
    problems += [f"announcement {name}: {p}" for p in compare(record, posted)]
    if marked_unfinished(path):
        problems.append(f"announcement {name}: marked as not finished, with no later note")
    url = archive_of(path)
    if record.get("independent_copy") not in (None, url):
        problems.append(f"announcement {name}: the record names another copy than archive.txt")
    if url and not re.fullmatch(ARCHIVE, url):
        problems.append(f"announcement {name}: archive.txt is not a web.archive.org address")
    return problems + times(root, name, first_asked(record))[1]


def marked_unfinished(folder):
    """Each "finished after all" note answers one "not finished" note before it, no later one."""
    return len(list(folder.glob("NOTE-*-not-finished.md"))) > len(
        list(folder.glob("NOTE-*-finished-after-all.md"))
    )


def open_questions(root):
    """Every announced question that has no record, with what its notes say."""
    done = {
        json.loads(p.read_text(encoding="utf-8")).get("announcement")
        for p in (root / "records").glob("*/record.json")
    }
    return sorted(
        p.parent.name + (" (marked not finished)" if marked_unfinished(p.parent) else "")
        for p in (root / "questions").glob("*/announcement.json")
        if p.parent.name not in done
    )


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
    if len(argv) == 1:
        names = open_questions(Path(__file__).resolve().parent)
        print("announced, not yet finished:", ", ".join(names) or "none")
        return 0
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
    if name := record.get("announcement"):
        root = Path(argv[1]).resolve().parent.parent
        print(f"  announced: {times(root, name, first_asked(record))[0]}")
        print(f"  a commit date alone proves nothing; the time GitHub got it: {ACTIVITY}")
        if list((root / "questions" / name).glob("NOTE-*-not-finished.md")):
            print(f"  once marked not finished; see the notes in questions/{name}/")
        if url := archive_of(root / "questions" / name):
            print(f"  independent copy (only its form is checked here): {url}")
    else:
        print("  announced: no, this question was not posted before it was asked")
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
