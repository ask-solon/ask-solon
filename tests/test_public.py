"""The records hold, and verify.py fails when one is changed."""

import json
import re
import shutil
from pathlib import Path

import pytest
import verify

FOLDER = Path(__file__).resolve().parents[1] / "records"
RECORDS = sorted(p for p in FOLDER.iterdir() if p.is_dir())


@pytest.mark.parametrize("folder", RECORDS, ids=lambda p: p.name)
def test_record_holds(folder):
    assert verify.check(folder) == []


@pytest.mark.parametrize("same", [True, False])
def test_an_announced_question(tmp_path, same):
    folder = tmp_path / "records" / "r"
    shutil.copytree(RECORDS[0], folder)
    record = json.loads((folder / "record.json").read_text(encoding="utf-8"))
    posted = {"topic_id": record["topic_id"], "announced_on": "2026-01-01"}
    posted |= verify.announced_fields(record)
    if not same:
        posted["question"] = "Another question?"
    (tmp_path / "questions").mkdir()
    (tmp_path / "questions" / "q.json").write_text(json.dumps(posted), encoding="utf-8")
    problems = verify.check(folder)
    assert problems == ([] if same else ["announced question q.json: question differs"])


@pytest.mark.parametrize("folder", RECORDS, ids=lambda p: p.name)
def test_every_cited_id_is_in_the_prompt(folder):
    record = json.loads((folder / "record.json").read_text(encoding="utf-8"))
    for one in [record, *record["earlier_results"]]:
        shown = one["prompts"]["public"]
        for a in one["answers"]:
            cited = set(re.findall(r"\b(?:e|k|case)\d\d\b", a["text"] or ""))
            assert [c for c in sorted(cited) if c not in shown[a["wording"]]] == [], a["answer_id"]


@pytest.mark.parametrize("lose", ["drop", "twice"])
def test_a_missing_or_doubled_slot_fails(tmp_path, lose):
    folder = tmp_path / "record"
    shutil.copytree(RECORDS[0], folder)
    path = folder / "record.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["answers"] = record["answers"][1:] + ([record["answers"][1]] if lose == "twice" else [])
    path.write_text(json.dumps(record), encoding="utf-8")
    assert any("slots" in problem for problem in verify.check(folder))


def _pick(record, answer):
    other = [o["id"] for o in record["options"] if o["id"] != answer["pick"]][0]
    answer["pick"] = other


def _count(record, answer):
    record["counts"]["rounds"]["1"]["cannot_choose"] += 1


def _quote(record, answer):
    answer["quote"] = "words that are not in the answer"


def _answer(record, answer):
    answer["text"] += " And I changed my mind."


@pytest.mark.parametrize(
    ("change", "found"),
    [(_pick, "pick"), (_count, "counts"), (_quote, "quote"), (_answer, "answer text")],
)
@pytest.mark.parametrize("rehash", [False, True])
def test_a_change_fails(tmp_path, change, found, rehash):
    """Also with SHA256SUMS written anew: the checks do not lean on the file hash alone."""
    folder = tmp_path / "record"
    shutil.copytree(RECORDS[0], folder)
    path = folder / "record.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    change(record, next(a for a in record["answers"] if a["quote"]))
    path.write_text(json.dumps(record), encoding="utf-8")
    if rehash:
        names = ("record.json", "README.md", "prompt.md")
        lines = [f"{verify.sha((folder / n).read_bytes())}  {n}" for n in names]
        (folder / "SHA256SUMS").write_text("\n".join(lines) + "\n")
    assert any(found in problem for problem in verify.check(folder))
