"""Deterministic verifier. Reads the hidden spec in expected.json (uploaded with /tests at grading time).

One pytest case per answer field, so the log shows exactly which part of the answer was wrong.
"""
import json
import os
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
WORKSPACE = Path(os.environ.get("VTF_WORKSPACE", "/workspace"))
ANSWER = WORKSPACE / SPEC["answer_file"]
FLOAT_TOL = 0.01


def _load():
    assert ANSWER.exists(), f"{ANSWER} was not written"
    try:
        data = json.loads(ANSWER.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:  # pragma: no cover - message only
        pytest.fail(f"{ANSWER} is not valid JSON: {exc}")
    assert isinstance(data, dict), "answer must be a JSON object"
    return data


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def test_answer_is_json_object():
    _load()


@pytest.mark.parametrize("key", list(SPEC["fields"]))
def test_field(key):
    data = _load()
    assert key in data, f"missing key {key!r}"
    got, want, kind = data[key], SPEC["fields"][key]["value"], SPEC["fields"][key]["kind"]
    if kind == "int":
        assert _is_num(got) and float(got).is_integer(), f"{key}: expected integer, got {got!r}"
        assert int(got) == want, f"{key}: expected {want}, got {got}"
    elif kind == "float":
        assert _is_num(got), f"{key}: expected number, got {got!r}"
        assert abs(float(got) - want) <= FLOAT_TOL + 1e-9, f"{key}: expected {want}, got {got}"
    elif kind == "str":
        assert isinstance(got, str) and got.strip() == want, f"{key}: expected {want!r}, got {got!r}"
    elif kind == "bool":
        assert isinstance(got, bool) and got is want, f"{key}: expected {want}, got {got!r}"
    elif kind == "sorted_list":
        assert isinstance(got, list) and all(isinstance(x, str) for x in got), f"{key}: expected list of strings"
        assert sorted(x.strip() for x in got) == want, f"{key}: expected {want}, got {got}"
    elif kind == "list":
        assert isinstance(got, list) and [x.strip() for x in got] == want, f"{key}: expected {want}, got {got}"
    else:  # pragma: no cover
        pytest.fail(f"unknown kind {kind}")
