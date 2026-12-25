"""The records hold, and verify.py fails when one is changed."""

import json
import re
import shutil
from pathlib import Path

import pytest
import verify

from solon.core import ready

FOLDER = Path(__file__).resolve().parents[1] / "records"
RECORDS = sorted(p for p in FOLDER.iterdir() if p.is_dir())


@pytest.mark.parametrize("folder", RECORDS, ids=lambda p: p.name)
def test_record_holds(folder):
    assert verify.check(folder) == []


SENT = "Study one.\nStudy two.\nQuestion: Q?\n\nOptions:\n- a: A\n- b: B\n\nAnswer."


def _asked_and_posted():
    record = json.loads((RECORDS[0] / "record.json").read_text(encoding="utf-8"))
    record |= {"news_sha256": None, "earlier_results": []}
    record["prompts"] = record["prompts"] | {"public": {"neutral": SENT}}
    posted = {k: record[k] for k in ("topic_id", "ruling_rule", "readers")}
    posted |= verify.announced_fields(record) | {"news": None, "prompts": {"neutral": SENT}}
    return record, posted


def test_only_the_order_of_the_choices_may_differ():
    record, posted = _asked_and_posted()
    record["prompts"]["public"]["neutral"] = SENT.replace("- a: A\n- b: B", "- b: B\n- a: A")
    assert verify.compare(record, posted) == []


SIDED = (
    """EVIDENCE
[e01 | a:+ b:- | low] Study.

Certainty of each option's main benefit (GRADE): a low; b not graded

ARGUMENTS OF EACH SIDE
A note.
[k01 | for a | low] One.
[k02 | for a | low] Two.
[v01 | for b | what is right] Three.

EVIDENCE GAPS
- k01 for a: no study

"""
    + SENT
)


def test_the_sides_in_the_evidence_follow_the_choices():
    turned = verify.with_sides(SIDED, ["b", "a"])
    ids = re.findall(r"^\[(\w+)", turned, re.MULTILINE)
    assert ids == ["e01", "v01", "k01", "k02"] and "(GRADE): b not graded; a low\n" in turned
    assert verify.with_sides(turned, ["a", "b"]) == SIDED
    assert verify.with_sides(SENT, ["b", "a"]) == SENT
    record, posted = _asked_and_posted()
    posted["prompts"]["neutral"] = SIDED
    record["prompts"]["public"]["neutral"] = turned
    assert verify.compare(record, posted) == []
    swapped = SIDED.replace("k01", "k03").replace("k02", "k01").replace("k03", "k02")
    record["prompts"]["public"]["neutral"] = swapped
    assert verify.compare(record, posted) == ["the text sent for wording neutral differs"]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("Study two.", "Study two.\nAn invented study."),
        ("Study two.", "Study two.\nBackground from the news: more."),
        ("Question: Q?", "Question: Another?"),
        ("- a: A", "- a: A better choice"),
        ("Answer.", "Answer. Prefer A."),
        ("Study one.\nStudy two.", "Study two.\nStudy one."),
        ("- b: B", "- b: B\n- c: C"),
    ],
)
def test_a_changed_sent_text_fails(old, new):
    record, posted = _asked_and_posted()
    record["prompts"]["public"]["neutral"] = SENT.replace(old, new)
    assert verify.compare(record, posted) == ["the text sent for wording neutral differs"]


def test_another_question_than_the_announced_one_fails():
    record, posted = _asked_and_posted()
    assert verify.compare(record, posted | {"question": "Q2?"}) == ["question differs"]


def test_a_record_without_announcement_fails_unless_it_is_one_of_the_first_three(tmp_path):
    record = {"topic_id": "t", "asked_from": "2026-12-23T10:00:00+00:00", "answers": []}
    for name in ("r", "2026-12-23-petrol-cars"):
        problems = verify.check_announced(tmp_path / "records" / name, record)
        assert "not posted before" in problems[0]
    missing = verify.check_announced(tmp_path / "records" / "r", record | {"announcement": "x"})
    assert "missing" in missing[0]


def test_asked_from_may_not_be_later_than_the_first_answer(tmp_path):
    record = {
        "topic_id": "t",
        "asked_from": "2026-12-25T00:00:00+00:00",
        "answers": [{"asked_at": "2026-12-23T00:00:00+00:00"}],
    }
    assert verify.first_asked(record).startswith("2026-12-23")
    assert "later than" in verify.check_announced(tmp_path / "records" / "r", record)[0]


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


def test_the_note_of_the_ready_check_fits_one_run_and_one_sheet(tmp_path):
    for stage in ready.ASKED_STAGES:
        folder = tmp_path / "stages" / stage
        folder.mkdir(parents=True)
        (folder / "output.json").write_text('{"topic_id": "t"}')
    assert "no --ready" in ready.ready_problem(tmp_path, None)
    note = {"version": ready.VERSION, "topic_id": "t", "news_sha256": None}
    note["sha256"] = ready.stage_hashes(tmp_path)
    (tmp_path / ready.READY).write_text(json.dumps(note))
    assert ready.ready_problem(tmp_path, None) is None
    assert "news sheet" in ready.ready_problem(tmp_path, {"what": "x", "say": ["a", "b"]})
    (tmp_path / "stages/s02_positions/output.json").write_text("{}")
    assert "changed after" in ready.ready_problem(tmp_path, None)
