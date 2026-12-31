"""Export the chosen search model to ONNX for a server without PyTorch, and check its vectors.

    python -m search.export

Uses the model that the decision rule picked. Compares vectors on training and validation texts,
never on the test part. Writes models/<name>-onnx/ and results/search_export.json.
"""

import json
import shutil
import time
from pathlib import Path

import numpy as np
import onnxruntime
import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from transformers import AutoTokenizer

from risk.metrics import provenance, write_json
from search import benchmark, config, metrics
from search.encode import PASSAGE, QUERY, file_sha256, load_model

COMMAND = "python -m search.export"
# Set before the first export. Every single vector must be this close to the PyTorch one.
CLOSE = {"cosine": 0.999, "mrr": 0.002}
MAX_TOKENS = 512
# Smaller files are preferred, so they come first.
KINDS = {
    "int8": ["MatMul", "Gather"],  # all weights in 8 bits
    "int8-words": ["Gather"],  # only the word table, which is most of the file
    "float32": None,
}


class Sentence(torch.nn.Module):
    """Tokens in, one vector of length 1 out: the mean of the words, as E5 needs."""

    def __init__(self, model) -> None:
        super().__init__()
        self.words = model[0].auto_model

    def forward(self, input_ids, attention_mask):
        found = self.words(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
        mask = attention_mask.unsqueeze(-1).to(found.dtype)
        mean = (found * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
        return torch.nn.functional.normalize(mean, dim=1)


def onnx_vectors(path: Path, tokenizer, texts: list[str], batch: int = 16) -> np.ndarray:
    session = onnxruntime.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    rows = []
    for start in range(0, len(texts), batch):
        tokens = tokenizer(
            texts[start : start + batch],
            padding=True,
            truncation=True,
            max_length=MAX_TOKENS,
            return_tensors="np",
        )
        given = {k: tokens[k].astype(np.int64) for k in ("input_ids", "attention_mask")}
        rows.append(session.run(None, given)[0])
    return np.concatenate(rows)


def mrr(vectors: np.ndarray, part: benchmark.Part) -> float:
    """The last rows of vectors are the questions, then the notices, of this part."""
    asked, given = len(part.questions), len(part.notices)
    place = {notice.id: i for i, notice in enumerate(part.notices)}
    correct = np.array([place[q.notice] for q in part.questions])
    questions, notices = vectors[-asked - given : -given], vectors[-given:]
    return metrics.summary(metrics.ranks(questions, notices, correct))["mrr"]


def is_close(line: dict, original_mrr: float) -> bool:
    same_search = abs(line["validation_mrr"] - original_mrr) <= CLOSE["mrr"]
    return line["lowest_cosine"] >= CLOSE["cosine"] and same_search


def main() -> None:
    source = provenance(COMMAND)
    won = json.loads((config.RESULTS / "embeddings.json").read_text(encoding="utf-8"))
    tuned = won["decision"]["use_fine_tuned"]
    model = load_model(str(config.MODELS / config.VERSION) if tuned else None).eval()
    name = config.VERSION if tuned else config.BASE.split("/")[1]
    folder = config.MODELS / f"{name}-onnx"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)

    example = model.tokenizer(["query: a", "passage: a longer one"], padding=True)
    tensors = tuple(torch.tensor(example[k]) for k in ("input_ids", "attention_mask"))
    size = {0: torch.export.Dim.DYNAMIC, 1: torch.export.Dim.DYNAMIC}
    full = folder / "float32.onnx"
    torch.onnx.export(
        Sentence(model).eval(),
        tensors,
        str(full),
        input_names=["input_ids", "attention_mask"],
        output_names=["sentence_vector"],
        dynamic_shapes={"input_ids": size, "attention_mask": size},
        dynamo=True,
        external_data=False,
    )
    for kind, layers in KINDS.items():
        if layers:
            quantize_dynamic(
                full,
                folder / f"{kind}.onnx",
                op_types_to_quantize=layers,
                weight_type=QuantType.QInt8,
            )
    model.tokenizer.save_pretrained(str(folder))
    tokenizer = AutoTokenizer.from_pretrained(str(folder))

    train, validation = benchmark.load("train"), benchmark.load("validation")
    texts = [QUERY + q.text for q in train.questions] + [PASSAGE + n.text for n in train.notices]
    texts.append(PASSAGE + "\n".join(n.text for n in train.notices))  # longer than the limit
    texts += [QUERY + q.text for q in validation.questions]
    texts += [PASSAGE + n.text for n in validation.notices]
    started = time.perf_counter()
    expected = model.encode(texts, normalize_embeddings=True, batch_size=16)
    torch_seconds = time.perf_counter() - started
    original_mrr = mrr(expected, validation)

    files = {}
    for kind in KINDS:
        path = folder / f"{kind}.onnx"
        started = time.perf_counter()
        found = onnx_vectors(path, tokenizer, texts)
        seconds = time.perf_counter() - started
        cosine = (found * expected).sum(axis=1)
        line = {
            "megabytes": round(path.stat().st_size / 1e6, 1),
            "sha256": file_sha256(path),
            "lowest_cosine": float(cosine.min()),
            "mean_cosine": float(cosine.mean()),
            "validation_mrr": mrr(found, validation),
            "milliseconds_per_text": round(1000 * seconds / len(texts), 2),
        }
        files[kind] = line | {"close_enough": is_close(line, original_mrr)}
        print(kind, files[kind])
    chosen = next((kind for kind in KINDS if files[kind]["close_enough"]), None)
    write_json(
        config.RESULTS / "search_export.json",
        {
            "what": "ONNX copies of the chosen search model against PyTorch. No test questions.",
            "source": source,
            "model": name,
            "base_model": {"name": config.BASE, "revision": config.BASE_REVISION},
            "texts_compared": len(texts),
            "limits_set_before": CLOSE,
            "pytorch": {
                "validation_mrr": original_mrr,
                "milliseconds_per_text": round(1000 * torch_seconds / len(texts), 2),
            },
            "files": files,
            "chosen": chosen,
        },
    )
    print("chosen", chosen, "| PyTorch MRR", original_mrr)


if __name__ == "__main__":
    main()
