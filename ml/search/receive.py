"""Check the file that came back from Colab, then put its parts in place.

    python -m search.receive C:/Users/.../Downloads/edunest-search-model.zip

Nothing is installed unless every check passes.
"""

import argparse
import json
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from search import config
from search.encode import file_sha256, load_model

MODEL = f"models/{config.VERSION}"
VALIDATION = "results/search_validation.json"
RUNS = "mlflow-search.db"
CODE = ["ml/search/train.py", "ml/search/encode.py", "ml/search/config.py", "evals/search"]


def unpack(archive: Path, folder: Path) -> None:
    """Only the expected files; a name that points anywhere else is refused."""
    with zipfile.ZipFile(archive) as files:
        for name in files.namelist():
            known = name in (VALIDATION, RUNS) or name.startswith(f"{MODEL}/")
            if not known or ".." in Path(name).parts:
                raise SystemExit(f"Unexpected file in the archive: {name}")
        files.extractall(folder)


def check_record(folder: Path) -> dict:
    """The model is the one that its validation file describes, made with our benchmark."""
    record = json.loads((folder / VALIDATION).read_text(encoding="utf-8"))
    found = file_sha256(folder / MODEL / "model.safetensors")
    checks = {
        "model file has the recorded SHA-256": found == record["model_sha256"],
        "model version": record["model_version"] == config.VERSION,
        "starting model": record["base_model"]["revision"] == config.BASE_REVISION,
        "approved benchmark": record["benchmark_sha256"] == config.BENCHMARK_SHA256,
        "code was committed": record["source"]["uncommitted_code"] is False,
    }
    for name, passed in checks.items():
        print("ok  " if passed else "FAIL", name)
    if not all(checks.values()):
        raise SystemExit("Not installed: this is not the right model file.")
    return record


def check_code(commit: str) -> None:
    done = subprocess.run(  # noqa: S603
        ["git", "diff", "--quiet", commit, "--", *CODE],  # noqa: S607
        cwd=config.ROOT,
        check=False,
    )
    if done.returncode:
        raise SystemExit("Not installed: the training code differs from the code in this folder.")
    print("ok   same training code as in this folder")


def check_weights(folder: Path) -> None:
    """Same shape as the original, word table untouched, other weights trained."""
    import torch

    old = load_model().state_dict()
    new = load_model(str(folder / MODEL)).state_dict()
    if {k: v.shape for k, v in old.items()} != {k: v.shape for k, v in new.items()}:
        raise SystemExit("Not installed: the model has another shape.")
    changed = {key for key in old if not torch.equal(old[key], new[key])}
    if not changed or any("word_embeddings" in key for key in changed):
        raise SystemExit("Not installed: the weights are not those of our training.")
    print(f"ok   {len(changed)} of {len(old)} weight tables were trained, the word table was not")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    archive = parser.parse_args().archive
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name:
        folder = Path(name)
        unpack(archive, folder)
        record = check_record(folder)
        check_code(record["source"]["commit"])
        check_weights(folder)
        shutil.rmtree(config.ROOT / MODEL, ignore_errors=True)
        shutil.copytree(folder / MODEL, config.ROOT / MODEL)
        for file in (VALIDATION, RUNS):
            shutil.copyfile(folder / file, config.ROOT / file)
    print("Installed. Chosen on validation:", record["chosen"])


if __name__ == "__main__":
    main()
