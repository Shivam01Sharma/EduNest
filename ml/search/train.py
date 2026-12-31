"""Fine-tune the search model. Settings and checkpoint are chosen on validation only.

    python -m search.train --measure   # original model on validation, and the speed of 6 steps
    python -m search.train             # all settings; needs a GPU, see notebooks/

Never reads the test part. Writes models/<version>/ and results/search_validation.json.
"""

import argparse
import os
import shutil
import time

os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")

import mlflow
import psutil
import torch
from datasets import Dataset
from sentence_transformers import (
    SentenceTransformerTrainer,
    SentenceTransformerTrainingArguments,
)
from sentence_transformers.sentence_transformer.losses import MultipleNegativesRankingLoss
from transformers import TrainerCallback, set_seed

from risk.metrics import provenance, write_json
from search import benchmark, config
from search.encode import (
    PASSAGE,
    QUERY,
    by_language,
    file_sha256,
    load_model,
    rank_part,
    refuse_changed_benchmark,
)

COMMAND = "python -m search.train"
BATCH = 16
EPOCHS = 3
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
# scale divides differences between similarities: a higher one is stricter. E5 puts all
# similarities close together, so the library default of 20 may be too soft.
SETTINGS = [
    {"learning_rate": rate, "scale": scale} for rate in (2e-5, 5e-5) for scale in (20.0, 50.0)
]


def examples(part: benchmark.Part) -> Dataset:
    """Question, its notice, and the three other notices of the topic as hard negatives.

    Those have the same wording with another date, class or place.
    """
    notices = {notice.id: notice for notice in part.notices}
    rows = []
    for question in part.questions:
        others = [n for n in part.notices if n.topic == question.topic and n.id != question.notice]
        row = {"anchor": QUERY + question.text, "positive": PASSAGE + notices[question.notice].text}
        rows.append(row | {f"negative_{i}": PASSAGE + n.text for i, n in enumerate(others, 1)})
    return Dataset.from_list(rows)


def freeze_words(model) -> None:
    """The word table is 80% of the weights. Training it needs over 1 GB more memory, and 720
    questions touch very few of its 250,000 words."""
    model[0].auto_model.embeddings.word_embeddings.weight.requires_grad = False


class Validate(TrainerCallback):
    """Score validation after every epoch and keep the best checkpoint of all runs."""

    def __init__(self, part: benchmark.Part, best: dict, settings: dict) -> None:
        self.part, self.best, self.settings = part, best, settings
        self.history: list[dict] = []

    def on_epoch_end(self, args, state, control, model=None, **kwargs) -> None:
        epoch = round(state.epoch)
        scores = by_language(rank_part(model, self.part), self.part)
        model.train()
        self.history.append({"epoch": epoch, **scores})
        for group, line in scores.items():
            for name, value in line.items():
                mlflow.log_metric(f"val_{group}_{name.replace('@', '_at_')}", value, step=epoch)
        if scores["all"]["mrr"] > self.best["mrr"]:
            self.best.update(mrr=scores["all"]["mrr"], epoch=epoch, **self.settings)
            shutil.rmtree(config.MODELS / config.VERSION, ignore_errors=True)
            model.save_pretrained(str(config.MODELS / config.VERSION))
        print(f"  epoch {epoch}: " + ", ".join(f"{k} {v:.4f}" for k, v in scores["all"].items()))


def trainer(settings: dict, data: Dataset, callbacks: list, max_steps: int = -1):
    set_seed(config.SEED)
    model = load_model(device=DEVICE)
    freeze_words(model)
    arguments = SentenceTransformerTrainingArguments(
        output_dir=str(config.MODELS / "work"),
        num_train_epochs=EPOCHS,
        max_steps=max_steps,
        per_device_train_batch_size=BATCH,
        learning_rate=settings["learning_rate"],
        warmup_steps=0.1,
        # Two questions of one topic in a batch would make a correct notice a wrong answer.
        batch_sampler="no_duplicates",
        dataloader_drop_last=True,
        use_cpu=DEVICE == "cpu",
        seed=config.SEED,
        data_seed=config.SEED,
        save_strategy="no",
        report_to="none",
        logging_strategy="no",
        disable_tqdm=True,
    )
    loss = MultipleNegativesRankingLoss(model, scale=settings["scale"])
    return SentenceTransformerTrainer(
        model=model, args=arguments, train_dataset=data, loss=loss, callbacks=callbacks
    )


def measure(data: Dataset, part: benchmark.Part) -> None:
    model = load_model()
    for group, line in by_language(rank_part(model, part), part).items():
        print(f"original, validation, {group}: {line}")
    del model
    process, steps = psutil.Process(), 6
    job = trainer(SETTINGS[-1], data, [], max_steps=steps)
    started = time.perf_counter()
    job.train()
    seconds = (time.perf_counter() - started) / steps
    whole = seconds * (len(data) // BATCH) * EPOCHS * len(SETTINGS) / 60
    print(f"{seconds:.2f} s per step; all settings: about {whole:.0f} minutes plus validation")
    print(f"peak memory {process.memory_info().peak_wset / 2**30:.2f} GB")
    print(f"still free {psutil.virtual_memory().available / 2**30:.2f} GB")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--measure", action="store_true")
    options = parser.parse_args()
    refuse_changed_benchmark()
    data, validation = examples(benchmark.load("train")), benchmark.load("validation")
    if options.measure:
        measure(data, validation)
        return

    source = provenance(COMMAND)
    original = by_language(rank_part(load_model(device=DEVICE), validation), validation)
    mlflow.set_tracking_uri(f"sqlite:///{(config.ROOT / 'mlflow-search.db').as_posix()}")
    mlflow.set_experiment(config.VERSION)
    best, runs = {"mrr": 0.0}, []
    for settings in SETTINGS:
        print(settings)
        with mlflow.start_run():
            mlflow.log_params(settings | {"batch": BATCH, "epochs": EPOCHS, "seed": config.SEED})
            callback = Validate(validation, best, settings)
            started = time.perf_counter()
            result = trainer(settings, data, [callback]).train()
            minutes = (time.perf_counter() - started) / 60
            mlflow.log_metrics({"minutes": minutes, "train_loss": result.training_loss})
        runs.append({**settings, "minutes": round(minutes, 1), "epochs": callback.history})
    shutil.rmtree(config.MODELS / "work", ignore_errors=True)
    write_json(
        config.RESULTS / "search_validation.json",
        {
            "what": "Validation only. The test part was not read.",
            "source": source,
            "model_version": config.VERSION,
            "base_model": {"name": config.BASE, "revision": config.BASE_REVISION},
            "benchmark_sha256": config.BENCHMARK_SHA256,
            "training": {
                "questions": len(data),
                "loss": "MultipleNegativesRankingLoss, 3 hard negatives from the same topic",
                "batch": BATCH,
                "seed": config.SEED,
                "word_table": "not trained, to save memory",
                "torch": torch.__version__,
                "device": torch.cuda.get_device_name() if DEVICE == "cuda" else "cpu",
            },
            "original": original,
            "runs": runs,
            "chosen": best,
            "model_sha256": file_sha256(config.MODELS / config.VERSION / "model.safetensors"),
        },
    )
    print("original", original["all"])
    print("chosen", best)


if __name__ == "__main__":
    main()
