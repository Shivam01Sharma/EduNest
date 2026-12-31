"""Only the right model file from Colab is accepted. Small fake files are used here."""

import json
import zipfile

import pytest

from search import config, receive
from search.encode import file_sha256


@pytest.fixture
def folder(tmp_path):
    weights = tmp_path / receive.MODEL / "model.safetensors"
    weights.parent.mkdir(parents=True)
    weights.write_bytes(b"weights")
    record = {
        "model_sha256": file_sha256(weights),
        "model_version": config.VERSION,
        "base_model": {"revision": config.BASE_REVISION},
        "benchmark_sha256": config.BENCHMARK_SHA256,
        "source": {"uncommitted_code": False},
    }
    path = tmp_path / receive.VALIDATION
    path.parent.mkdir()
    path.write_text(json.dumps(record), encoding="utf-8")
    return tmp_path


def test_the_right_file_is_accepted(folder):
    assert receive.check_record(folder)["model_version"] == config.VERSION


def test_a_changed_model_is_refused(folder):
    (folder / receive.MODEL / "model.safetensors").write_bytes(b"other weights")
    with pytest.raises(SystemExit, match="not the right model"):
        receive.check_record(folder)


@pytest.mark.parametrize("field", ["model_version", "base_model", "benchmark_sha256", "source"])
def test_another_origin_is_refused(folder, field):
    path = folder / receive.VALIDATION
    record = json.loads(path.read_text(encoding="utf-8"))
    record[field] = {"revision": "x", "uncommitted_code": True}
    path.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(SystemExit):
        receive.check_record(folder)


@pytest.mark.parametrize("name", ["../x.txt", "ml/search/train.py", f"{receive.MODEL}/../../x"])
def test_unexpected_files_are_refused(tmp_path, name):
    archive = tmp_path / "model.zip"
    with zipfile.ZipFile(archive, "w") as files:
        files.writestr(name, "x")
    with pytest.raises(SystemExit, match="Unexpected"):
        receive.unpack(archive, tmp_path / "out")
