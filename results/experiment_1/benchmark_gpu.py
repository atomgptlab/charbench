#!/usr/bin/env python3
"""Find the fastest training and generation batch sizes for one Experiment 1 model.

The script loads one model the way training does and measures, on this
cluster's GPU:

  training    a few training steps at batch 1, 2, 4, ... 128
              (no gradient accumulation, so this is the effective batch)
  generation  one batch generated up to the token limit at batch 8, 16, ... 256

A batch size counts only if the node's memory stays under MEMORY_LIMIT. Each
sweep stops at the first batch size that fails, does not fit, is expected not
to fit, or is no faster than the one before it. Only one dataset is used: the
one with the longest records, so the settings are safe for the other datasets.

Everything is written to benchmark_gpu/<model name>/:

  measurements.jsonl   one line per attempt, written as soon as it is known
  settings.json        the chosen batch sizes and the learning rate

Running out of memory on these nodes can kill the job without any Python
error. A "started" line is therefore written before every attempt. When the
job is submitted again, finished attempts are not repeated, and an attempt
that has a "started" line and nothing after it counts as a failure.

Run it through Slurm, one job per model:

    sbatch benchmark_gpu.sbatch              # all models
    sbatch --array=3 benchmark_gpu.sbatch    # only MODELS[3]
"""
import argparse
import gc
import json
import math
import os
import random
import shutil
import sys
import time
from functools import partial
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATASET_ROOT = REPO / "datasets" / "experiment_1"
OUT_DIR = HERE / "benchmark_gpu"

# The model list lives in make_model_dirs.py; import it.
sys.path.insert(0, str(HERE))
from make_model_dirs import MODELS, MODALITIES

# Same values as the training configs written by make_train_files.py.
ALPACA_PROMPT = "### Instruction:\n{}\n### Input:\n{}\n### Output:\n{}"
MAX_SEQ_LENGTH = 2048
SEED = 676767
LORA_TARGETS = [
    "q_proj", "k_proj", "v_proj", "o_proj",
    "gate_proj", "up_proj", "down_proj",
]

TRAIN_BATCHES = [1, 2, 4, 8, 16, 32, 64, 128]
GENERATION_BATCHES = [8, 16, 32, 64, 128, 256]
WARMUP_STEPS = 3     # training steps that are not timed (compilation happens here)
TIMED_STEPS = 10     # training steps that are timed
MEMORY_LIMIT = 0.80  # largest share of the node's memory that may be in use
TIE = 0.05           # speeds closer than this count as equal; the smaller batch wins

# Which model, and where to work. This comes before the heavy imports below on
# purpose: AtomGPT writes a folder of compiled code (atomgpt_compiled_cache)
# into the current folder, and every model's job needs a folder of its own.
parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
parser.add_argument("--model", type=int, required=True,
                    help="position of the model in MODELS (0 is the first)")
ARGS = parser.parse_args()
MODEL_CLASS, MODEL_NAME, REPO_ID, _, TRUST_REMOTE_CODE = MODELS[ARGS.model]
WORK_DIR = OUT_DIR / MODEL_NAME
LOG_FILE = WORK_DIR / "measurements.jsonl"
SETTINGS_FILE = WORK_DIR / "settings.json"
WORK_DIR.mkdir(parents=True, exist_ok=True)
os.chdir(WORK_DIR)
# Compiled code from an older version of AtomGPT must not be reused.
shutil.rmtree(WORK_DIR / "atomgpt_compiled_cache", ignore_errors=True)

import torch
from datasets import Dataset, load_from_disk
from atomgpt.inverse_models.loader import FastLanguageModel
from atomgpt.inverse_models.callbacks import date_time
from atomgpt.inverse_models.inverse_models import (
    load_alpaca_dataset,
    longest_output_tokens,
    pad_batch,
)
from peft import PeftModel
from torch.utils.data import SequentialSampler
from transformers import TrainerCallback
from trl import SFTConfig, SFTTrainer


# ---------------------------------------------------------------- memory

def node_memory_gb():
    """Return (total, used) memory of this node in GB.

    The GPU has no memory of its own on these nodes: it shares the node's
    memory with the CPU, so this is the number that must not run out.
    """
    kilobytes = {}
    with open("/proc/meminfo") as f:
        for line in f:
            name, amount = line.split(":")
            kilobytes[name] = int(amount.split()[0])
    total = kilobytes["MemTotal"] / 1e6
    used = (kilobytes["MemTotal"] - kilobytes["MemAvailable"]) / 1e6
    return total, used


def free_gpu_memory():
    gc.collect()
    torch.cuda.empty_cache()


def memory_numbers():
    """Memory figures taken right after a measurement, before anything is freed."""
    return {
        "node_used_gb": round(node_memory_gb()[1], 2),
        "torch_peak_allocated_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2),
        "torch_peak_reserved_gb": round(torch.cuda.max_memory_reserved() / 1e9, 2),
    }


# ---------------------------------------------------------------- the log

def read_log():
    """Return the last line written for each (kind, batch) by earlier jobs."""
    last = {}
    if LOG_FILE.exists():
        for line in LOG_FILE.read_text().splitlines():
            entry = json.loads(line)
            last[(entry["kind"], entry["batch"])] = entry
    return last


def write_log(entry):
    """Add one line to the log and make sure it is on disk before going on."""
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")
        f.flush()
        os.fsync(f.fileno())
    print(entry, flush=True)


# ---------------------------------------------------------------- data and model

def longest_dataset():
    """Return the folder of the dataset that holds the longest record.

    Memory use grows with the length of a record, so the benchmark uses the
    dataset with the longest one. Only formula_signal_spg is looked at: of
    the four configurations it has the longest prompt.
    """
    best_folder, best_length = None, 0
    for modality in MODALITIES:
        folder = DATASET_ROOT / modality / "formula_signal_spg"
        for split in load_from_disk(str(folder)).values():
            length = max(
                len(prompt) + len(output)
                for prompt, output in zip(split["input"], split["output"])
            )
            if length > best_length:
                best_folder, best_length = folder, length
    return best_folder


def load_model():
    """Load the model and add LoRA, the same way AtomGPT's training does."""
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=REPO_ID,
        max_seq_length=MAX_SEQ_LENGTH,
        dtype=None,
        load_in_4bit=True,
        trust_remote_code=TRUST_REMOTE_CODE,
    )
    # Multimodal models (Gemma 3 4B and larger) return a processor; the text
    # tokenizer is inside it.
    if hasattr(tokenizer, "tokenizer"):
        tokenizer = tokenizer.tokenizer
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token or tokenizer.unk_token

    if not isinstance(model, PeftModel):
        module_names = {name.split(".")[-1] for name, _ in model.named_modules()}
        model = FastLanguageModel.get_peft_model(
            model,
            r=16,
            target_modules=[t for t in LORA_TARGETS if t in module_names],
            lora_alpha=16,
            lora_dropout=0,
            bias="none",
            use_gradient_checkpointing=False,
            random_state=3407,
            use_rslora=False,
            loftq_config=None,
        )
    return model, tokenizer


# ---------------------------------------------------------------- training

class StepTimer(TrainerCallback):
    """Note the time at the end of every training step."""

    def __init__(self):
        self.times = []

    def on_step_end(self, args, state, control, **kwargs):
        torch.cuda.synchronize()  # wait until the GPU has finished the step
        self.times.append(time.time())


class InOrderTrainer(SFTTrainer):
    """The trainer used in training, except that it takes the records in the
    order they are given instead of shuffling them."""

    def _get_train_sampler(self):
        return SequentialSampler(self.train_dataset)


def measure_training(model, tokenizer, records, batch):
    """Train for a few steps at this batch size; return the speed and memory.

    records is the tokenized training set: one list of token ids per record.

    The steps that are not timed all use the longest records of the training
    set. That is the largest batch a real run can meet, so it gives the peak
    memory. The timed steps use a random sample of records, sorted by length
    so that each batch holds records of similar length, as in training.
    """
    by_length = sorted(range(len(records)), key=lambda i: len(records[i]), reverse=True)
    longest = by_length[:batch]
    sample = random.Random(SEED).sample(range(len(records)), TIMED_STEPS * batch)
    sample.sort(key=lambda i: len(records[i]), reverse=True)
    order = longest * WARMUP_STEPS + sample

    dataset = Dataset.from_dict({
        "input_ids": [records[i] for i in order],
        "attention_mask": [[1] * len(records[i]) for i in order],
    })
    dataset.set_format(type="torch", columns=["input_ids", "attention_mask"])

    timer = StepTimer()
    trainer = InOrderTrainer(
        model=model,
        processing_class=tokenizer,
        train_dataset=dataset,
        data_collator=partial(pad_batch, pad_token_id=tokenizer.pad_token_id),
        callbacks=[timer],
        args=SFTConfig(
            max_seq_length=MAX_SEQ_LENGTH,
            per_device_train_batch_size=batch,
            gradient_accumulation_steps=1,
            learning_rate=2e-4,
            lr_scheduler_type="linear",
            max_steps=WARMUP_STEPS + TIMED_STEPS,
            logging_steps=10,
            optim="adamw_8bit",
            seed=SEED,
            save_strategy="no",
            report_to="none",
            output_dir=str(WORK_DIR / "trainer_output"),
        ),
    )

    FastLanguageModel.for_training(model, use_gradient_checkpointing=False)
    torch.cuda.reset_peak_memory_stats()
    trainer.train()
    memory = memory_numbers()

    start = timer.times[WARMUP_STEPS - 1]  # the end of the last untimed step
    stop = timer.times[-1]
    seconds = stop - start
    tokens = sum(len(records[i]) for i in sample)
    return {
        "start": date_time(start),
        "stop": date_time(stop),
        "seconds": round(seconds, 2),
        "tokens": tokens,
        "tokens_per_second": round(tokens / seconds, 1),
        "examples_per_second": round(TIMED_STEPS * batch / seconds, 2),
        **memory,
    }


# ---------------------------------------------------------------- generation

def measure_generation(model, tokenizer, prompts, batch, max_new_tokens):
    """Generate one batch up to the token limit; return the speed and memory.

    Every sequence is made to run to the limit (min_new_tokens), so the
    result does not depend on when a model happens to stop, and the memory is
    the most a batch of this size can need. The first prompt is the longest
    one of the validation set; padding makes the others as long.
    """
    FastLanguageModel.for_inference(model)
    inputs = tokenizer(
        prompts[:batch],
        return_tensors="pt",
        padding=True,
        padding_side="left",
    ).to("cuda")
    prompt_tokens = inputs["input_ids"].shape[1]

    # A few tokens first, so that one-time setup is not part of the timing.
    model.generate(**inputs, max_new_tokens=4, use_cache=True, do_sample=False)

    torch.cuda.reset_peak_memory_stats()
    torch.cuda.synchronize()
    start = time.time()
    outputs = model.generate(
        **inputs,
        max_new_tokens=max_new_tokens,
        min_new_tokens=max_new_tokens,
        use_cache=True,
        do_sample=False,
    )
    torch.cuda.synchronize()
    stop = time.time()
    memory = memory_numbers()

    seconds = stop - start
    tokens = (outputs.shape[1] - prompt_tokens) * batch
    return {
        "start": date_time(start),
        "stop": date_time(stop),
        "seconds": round(seconds, 2),
        "prompt_tokens": prompt_tokens,
        "tokens": tokens,
        "tokens_per_second": round(tokens / seconds, 1),
        **memory,
    }


# ---------------------------------------------------------------- sweep and choice

def sweep(kind, batch_sizes, measure, base_used_gb, limit_gb):
    """Measure the batch sizes from small to large; return the ones that fit.

    measure(batch) does one measurement. base_used_gb is the node's memory in
    use with the model loaded and nothing running.
    """
    earlier = read_log()
    fitting = []
    for batch in batch_sizes:
        entry = earlier.get((kind, batch))

        if entry is None:
            if fitting:
                # Twice the batch needs about twice the memory on top of the
                # model itself. Do not try a size that is expected not to fit.
                last_used_gb = fitting[-1]["node_used_gb"]
                expected_gb = base_used_gb + 2 * (last_used_gb - base_used_gb)
                if expected_gb > limit_gb:
                    write_log({
                        "kind": kind, "batch": batch, "status": "skipped",
                        "reason": f"expected to need {expected_gb:.0f} GB;"
                                  f" the limit is {limit_gb:.0f} GB",
                    })
                    break
            write_log({"kind": kind, "batch": batch, "status": "started",
                       "time": date_time(time.time())})
            try:
                entry = {"kind": kind, "batch": batch, "status": "done"}
                entry.update(measure(batch))
            except Exception as error:  # includes torch's out-of-memory error
                entry = {"kind": kind, "batch": batch, "status": "failed",
                         "error": f"{type(error).__name__}: {error}"[:500]}
            write_log(entry)
            free_gpu_memory()

        elif entry["status"] == "started":
            # An earlier job began this attempt and never finished it: it was
            # killed, most likely for running out of memory.
            entry = {"kind": kind, "batch": batch, "status": "failed",
                     "error": "the job was killed during this attempt"}
            write_log(entry)

        if entry["status"] != "done":
            break
        if entry["node_used_gb"] > limit_gb:
            break
        fitting.append(entry)
        if len(fitting) > 1 and entry["tokens_per_second"] <= fitting[-2]["tokens_per_second"]:
            break
    return fitting


def choose(fitting):
    """Return the smallest batch that is as fast as the fastest, within TIE.

    For training, a smaller batch at the same speed means more weight updates
    per epoch at no cost in time.
    """
    fastest = max(entry["tokens_per_second"] for entry in fitting)
    for entry in fitting:  # from small to large
        if entry["tokens_per_second"] >= (1 - TIE) * fastest:
            return entry


# ---------------------------------------------------------------- main

def main():
    print(f"Model: {REPO_ID}   node: {os.uname().nodename}", flush=True)
    total_gb, _ = node_memory_gb()
    limit_gb = MEMORY_LIMIT * total_gb

    dataset_dir = longest_dataset()
    print("Dataset with the longest record:", dataset_dir, flush=True)
    train, validation, test = load_alpaca_dataset(str(dataset_dir))

    model, tokenizer = load_model()
    free_gpu_memory()
    _, base_used_gb = node_memory_gb()
    print(f"Node memory: {total_gb:.0f} GB in total, {base_used_gb:.0f} GB in use"
          f" with the model loaded, limit {limit_gb:.0f} GB", flush=True)

    # The training records, turned into text and token ids as in training.
    texts = [
        ALPACA_PROMPT.format(r["instruction"], r["input"], r["output"])
        + tokenizer.eos_token
        for r in train
    ]
    records = tokenizer(texts, truncation=True, max_length=MAX_SEQ_LENGTH)["input_ids"]

    # The limit on generated tokens, by the same rule as AtomGPT's training.
    max_new_tokens = 25 + max(
        longest_output_tokens(split, tokenizer)
        for split in (train, validation, test)
    )
    print("max_new_tokens", max_new_tokens, flush=True)

    # The prompts for generation: the longest one first, then the validation
    # records in a random order.
    prompts = [
        ALPACA_PROMPT.format(r["instruction"], r["input"], "") for r in validation
    ]
    random.Random(SEED).shuffle(prompts)
    prompts.insert(0, max(prompts, key=len))

    train_fitting = sweep(
        "train",
        TRAIN_BATCHES,
        lambda batch: measure_training(model, tokenizer, records, batch),
        base_used_gb,
        limit_gb,
    )
    generation_fitting = sweep(
        "generate",
        GENERATION_BATCHES,
        lambda batch: measure_generation(model, tokenizer, prompts, batch, max_new_tokens),
        base_used_gb,
        limit_gb,
    )

    if not train_fitting or not generation_fitting:
        sys.exit("No batch size worked for training or for generation; "
                 f"see {LOG_FILE}. No settings were written.")

    train_choice = choose(train_fitting)
    generation_choice = choose(generation_fitting)
    train_batch = train_choice["batch"]
    settings = {
        "model_class": MODEL_CLASS,
        "model_name": MODEL_NAME,
        "repo_id": REPO_ID,
        # The settings for the training config.
        "per_device_train_batch_size": train_batch,
        "gradient_accumulation_steps": 1,
        # Square-root rule: 2e-4 at batch 8, scaled with the root of the batch.
        "learning_rate": float(f"{2e-4 * math.sqrt(train_batch / 8):.3g}"),
        "gen_batch_size": generation_choice["batch"],
        # What they were chosen from.
        "train_examples_per_second": train_choice["examples_per_second"],
        "train_tokens_per_second": train_choice["tokens_per_second"],
        "train_node_used_gb": train_choice["node_used_gb"],
        "generation_tokens_per_second": generation_choice["tokens_per_second"],
        "generation_node_used_gb": generation_choice["node_used_gb"],
        "max_new_tokens": max_new_tokens,
        "dataset": str(dataset_dir),
        "node": os.uname().nodename,
        "node_total_gb": round(total_gb, 1),
        "memory_limit_gb": round(limit_gb, 1),
        "written": date_time(time.time()),
    }
    SETTINGS_FILE.write_text(json.dumps(settings, indent=4) + "\n")
    print("Settings written to", SETTINGS_FILE)
    print(json.dumps(settings, indent=4), flush=True)


if __name__ == "__main__":
    main()
