"""Every result file is strict JSON that a browser can read, and says where it came from."""

import json

import pytest

from risk import config
from risk.metrics import write_json

FILES = sorted(config.RESULTS.rglob("*.json"))


def refuse(name: str):
    raise ValueError(f"{name} is not valid JSON")


def test_there_are_result_files():
    assert {"risk_model.json", "risk_shift.json", "risk_validation.json"} <= {
        path.name for path in FILES
    }


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.name)
def test_result_file_is_strict_json_with_its_source(path):
    result = json.loads(path.read_text(encoding="utf-8"), parse_constant=refuse)
    assert {"date", "commit", "command"} <= set(result["source"])


def test_missing_numbers_are_written_as_null(tmp_path):
    path = tmp_path / "result.json"
    write_json(path, {"a": [{"b": float("nan")}, 1.5]})
    assert json.loads(path.read_text(encoding="utf-8")) == {"a": [{"b": None}, 1.5]}
