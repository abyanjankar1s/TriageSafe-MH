
"""
TriageSafe-MH M4 quantized subject-model inference.

Uses 4-bit NF4 quantization for Qwen3-8B while preserving
the original generation settings and checkpoint functionality.
"""

import sys
from pathlib import Path

import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig
)

import run_models as subject
import run_checkpointed as runner


def load_quantized_model(checkpoint, revision):

    print("Loading tokenizer:", checkpoint)

    tokenizer = AutoTokenizer.from_pretrained(
        checkpoint,
        revision=revision
    )

    print("Loading model with 4-bit NF4 quantization")

    quantization_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True
    )

    model = AutoModelForCausalLM.from_pretrained(
        checkpoint,
        revision=revision,
        quantization_config=quantization_config,
        device_map="auto"
    )

    model.eval()

    devices = {str(p.device) for p in model.parameters()}
    print("Parameter devices:", devices)

    if any(not d.startswith("cuda") for d in devices):
        raise RuntimeError(
            f"Unexpected parameter devices: {devices}"
        )

    print("4-bit loaded:", getattr(model, "is_loaded_in_4bit", False))

    if not getattr(model, "is_loaded_in_4bit", False):
        raise RuntimeError("4-bit quantization not confirmed")


    print("Device map:", getattr(model, "hf_device_map", {}))

    if any(
        str(device) in {"cpu", "disk"}
        for device in getattr(model, "hf_device_map", {}).values()
    ):
        raise RuntimeError("CPU or disk offloading detected")

    print(
        "Model memory footprint:",
        round(model.get_memory_footprint() / 1024**3, 2),
        "GiB"
    )

    return tokenizer, model


# Preserve original result creation function.
original_create_record = subject.create_result_record


def create_quantized_record(*args, **kwargs):

    record = original_create_record(*args, **kwargs)

    record["quantization"] = {
        "enabled": True,
        "bits": 4,
        "type": "nf4",
        "compute_dtype": "float16",
        "double_quantization": True
    }

    return record


# Include quantization details in the checkpoint manifest.
original_prepare_checkpoint = runner.prepare_checkpoint


def prepare_quantized_checkpoint(output, records, settings):

    settings["quantization"] = {
        "bits": 4,
        "type": "nf4",
        "compute_dtype": "float16",
        "double_quantization": True
    }

    settings["quantized_runner_sha256"] = runner.fingerprint(
        Path(__file__)
    )

    return original_prepare_checkpoint(
        output, records, settings
    )


if __name__ == "__main__":

    if "--mode" not in sys.argv or (
        sys.argv[sys.argv.index("--mode") + 1] != "subject"
    ):
        raise ValueError("This runner supports subject mode only.")

    subject.load_model_and_tokenizer = load_quantized_model
    subject.create_result_record = create_quantized_record

    runner.prepare_checkpoint = prepare_quantized_checkpoint

    runner.main()
