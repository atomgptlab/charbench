"""Verify that every non-Qwen3 model in Experiment 1 can load, accept LoRA, and do a forward pass.

Loads each model one at a time (unloading between models), applies LoRA with the
same target_modules used in training, tokenizes a sample prompt, runs one forward
pass, and reports success, GPU memory, and the LoRA target modules found.

If LoRA fails because a target module doesn't exist, the script captures the error
and prints every named module so the right targets can be identified.

Run on a GPU node:
    sbatch verify_models.sbatch
"""
import gc
import os
import shutil
import sys
import time
import traceback

import torch

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAMPLE_DATASET = f"{REPO}/datasets/experiment_1/ir/formula"

DESIRED_LORA_TARGETS = [
    "q_proj", "k_proj", "v_proj", "o_proj",
    "gate_proj", "up_proj", "down_proj",
]

MODELS = [
    ("unsloth/gemma-3-270m-it-unsloth-bnb-4bit", False),
    ("unsloth/gemma-3-1b-it-unsloth-bnb-4bit", False),
    ("unsloth/gemma-3-4b-it-unsloth-bnb-4bit", False),
    ("unsloth/gemma-3-12b-it-unsloth-bnb-4bit", False),
    ("unsloth/gemma-3-27b-it-unsloth-bnb-4bit", False),
    ("unsloth/GLM-4-32B-0414-unsloth-bnb-4bit", False),
    ("unsloth/gpt-oss-20b-unsloth-bnb-4bit", True),
]


def gpu_memory_mb():
    if torch.cuda.is_available():
        return torch.cuda.memory_allocated() / 1e6
    return 0.0


def clear_gpu():
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()


def find_matching_modules(model, targets):
    """Return the set of target names that match at least one module in the model."""
    matched = set()
    for name, _ in model.named_modules():
        for target in targets:
            if name.endswith(target):
                matched.add(target)
    return matched


def verify_one_model(model_name, trust_remote_code=False):
    """Load, apply LoRA, forward pass, and report. Returns a result dict."""
    # Import here so the script can print the header before loading heavy libs
    sys.path.insert(0, f"{REPO}/atomgpt")
    from atomgpt.inverse_models.loader import FastLanguageModel
    from peft import PeftModel

    result = {
        "model": model_name,
        "load_ok": False,
        "lora_ok": False,
        "forward_ok": False,
        "generate_ok": False,
        "error": None,
        "mem_after_load_mb": 0,
        "mem_after_lora_mb": 0,
        "mem_after_forward_mb": 0,
        "lora_targets_found": [],
        "lora_targets_missing": [],
        "all_module_names": [],
    }

    clear_gpu()

    # Load
    try:
        model, tokenizer = FastLanguageModel.from_pretrained(
            model_name=model_name,
            max_seq_length=2048,
            dtype=None,
            load_in_4bit=True,
            trust_remote_code=trust_remote_code,
        )
        # Multimodal models return a Processor; extract the text tokenizer.
        if hasattr(tokenizer, "tokenizer"):
            print(f"  Extracted text tokenizer from {type(tokenizer).__name__}")
            tokenizer = tokenizer.tokenizer
        result["load_ok"] = True
        result["mem_after_load_mb"] = round(gpu_memory_mb(), 1)
        print(f"  Loaded. GPU memory: {result['mem_after_load_mb']:.0f} MB")
    except Exception as e:
        result["error"] = f"load: {e}"
        traceback.print_exc()
        return result

    # Check which LoRA targets exist in this model
    matched = find_matching_modules(model, DESIRED_LORA_TARGETS)
    result["lora_targets_found"] = sorted(matched)
    result["lora_targets_missing"] = sorted(set(DESIRED_LORA_TARGETS) - matched)
    if result["lora_targets_missing"]:
        print(f"  Skipping absent LoRA targets: {result['lora_targets_missing']}")

    # Collect all module names (for diagnosing target_modules mismatches)
    result["all_module_names"] = [name for name, _ in model.named_modules() if name]

    # Apply LoRA only to targets that exist
    lora_targets = sorted(matched)
    if not isinstance(model, PeftModel):
        try:
            model = FastLanguageModel.get_peft_model(
                model,
                r=16,
                target_modules=lora_targets,
                lora_alpha=16,
                lora_dropout=0,
                bias="none",
                use_gradient_checkpointing=False,
                random_state=3407,
                use_rslora=False,
                loftq_config=None,
            )
            result["lora_ok"] = True
            result["mem_after_lora_mb"] = round(gpu_memory_mb(), 1)
            print(f"  LoRA applied to {lora_targets}. GPU memory: {result['mem_after_lora_mb']:.0f} MB")
        except Exception as e:
            result["error"] = f"lora: {e}"
            traceback.print_exc()
            return result
    else:
        result["lora_ok"] = True
        result["mem_after_lora_mb"] = round(gpu_memory_mb(), 1)

    # Forward pass
    try:
        FastLanguageModel.for_training(model, use_gradient_checkpointing=False)
        sample_text = (
            "### Instruction:\nBelow is a description of a material.\n"
            "### Input:\nThe chemical formula is: Si.\n"
            "Generate atomic structure description with lattice lengths, "
            "angles, coordinates and atom types.\n### Output:\n"
        )
        inputs = tokenizer(
            sample_text,
            return_tensors="pt",
            truncation=True,
            max_length=2048,
        ).to("cuda")
        with torch.no_grad():
            outputs = model(**inputs)
        loss_value = outputs.loss
        result["forward_ok"] = True
        result["mem_after_forward_mb"] = round(gpu_memory_mb(), 1)
        print(f"  Forward pass OK. Loss: {loss_value}. GPU memory: {result['mem_after_forward_mb']:.0f} MB")
    except Exception as e:
        result["error"] = f"forward: {e}"
        traceback.print_exc()
        return result

    # Generation (what the eval and early-stopping callbacks use)
    try:
        FastLanguageModel.for_inference(model)
        gen_text = (
            "### Instruction:\nBelow is a description of a material.\n"
            "### Input:\nThe chemical formula is: Si.\n"
            "Generate atomic structure description with lattice lengths, "
            "angles, coordinates and atom types.\n### Output:\n"
        )
        inputs = tokenizer(gen_text, return_tensors="pt").to("cuda")
        outputs = model.generate(
            **inputs,
            max_new_tokens=64,
            use_cache=True,
            do_sample=False,
        )
        decoded = tokenizer.decode(outputs[0], skip_special_tokens=True)
        result["generate_ok"] = True
        print(f"  Generation OK. First 120 chars: {decoded[:120]!r}")
    except Exception as e:
        result["error"] = f"generate: {e}"
        traceback.print_exc()

    return result


def main():
    # Clear the Unsloth compiled cache so the patched lora_forward is used.
    cache_dir = os.path.join(os.path.dirname(__file__), "atomgpt_compiled_cache")
    if os.path.isdir(cache_dir):
        shutil.rmtree(cache_dir)
        print(f"Cleared compiled cache: {cache_dir}")

    print("=" * 70)
    print("Experiment 1 model verification")
    print(f"Models to verify: {len(MODELS)}")
    print(f"Desired LoRA targets: {DESIRED_LORA_TARGETS}")
    print("=" * 70)

    results = []
    for i, (model_name, trust_remote_code) in enumerate(MODELS, 1):
        print(f"\n[{i}/{len(MODELS)}] {model_name} (trust_remote_code={trust_remote_code})")
        t0 = time.time()
        result = verify_one_model(model_name, trust_remote_code=trust_remote_code)
        result["time_s"] = round(time.time() - t0, 1)
        results.append(result)
        print(f"  Time: {result['time_s']:.0f}s")

        # Unload before the next model
        clear_gpu()
        # Force-unload all model-related objects
        for var in list(locals().keys()):
            if var not in ("results", "i", "model_name", "t0", "result"):
                try:
                    del locals()[var]
                except Exception:
                    pass
        clear_gpu()

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    for r in results:
        short = r["model"].split("/")[-1]
        status = []
        if r["load_ok"]:
            status.append("load OK")
        if r["lora_ok"]:
            status.append("lora OK")
        if r["forward_ok"]:
            status.append("fwd OK")
        if r["generate_ok"]:
            status.append("gen OK")
        if r["error"]:
            status.append(f"ERROR: {r['error'][:80]}")
        mem = r["mem_after_lora_mb"] or r["mem_after_load_mb"]
        print(f"  {short:<50} {', '.join(status)}  [{mem:.0f} MB, {r['time_s']:.0f}s]")
        if r["lora_targets_missing"]:
            print(f"    Missing LoRA targets: {r['lora_targets_missing']}")

    # Print module names for any model that failed LoRA
    for r in results:
        if not r["lora_ok"] and r["all_module_names"]:
            short = r["model"].split("/")[-1]
            print(f"\nModule names for {short} (for diagnosing LoRA targets):")
            # Print unique suffixes
            suffixes = set()
            for name in r["all_module_names"]:
                parts = name.split(".")
                if len(parts) >= 1:
                    suffixes.add(parts[-1])
            for s in sorted(suffixes):
                print(f"  {s}")

    failed = [r for r in results if r["error"]]
    if failed:
        print(f"\n{len(failed)} model(s) had errors.")
        sys.exit(1)
    else:
        print(f"\nAll {len(results)} models passed.")


if __name__ == "__main__":
    main()
