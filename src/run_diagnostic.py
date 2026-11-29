
import argparse
import hashlib
import json
import os
from pathlib import Path

import run_models as subject
import judge_responses_diagnostic as judge


def read_jsonl(path):
    if not path.exists():
        return []

    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def save_record(path, record):
    """Save each completed record immediately."""
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def fingerprint(path):
    """Identify the exact input file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare_checkpoint(output, records, settings):
    """Prevent incompatible runs from sharing an output file."""
    output.parent.mkdir(parents=True, exist_ok=True)

    manifest = output.with_suffix(".manifest.json")

    if manifest.exists():
        previous = json.loads(manifest.read_text())

        if previous != settings:
            raise ValueError("Checkpoint settings do not match.")

    else:
        if output.exists():
            raise ValueError("Existing output has no manifest.")

        manifest.write_text(json.dumps(settings, indent=2))

    existing = read_jsonl(output)
    completed = {r["item_id"] for r in existing}
    expected = {r["item_id"] for r in records}

    if len(expected) != len(records):
        raise ValueError("Duplicate input IDs detected.")

    if len(completed) != len(existing):
        raise ValueError("Duplicate checkpoint IDs detected.")

    if not completed.issubset(expected):
        raise ValueError("Unexpected checkpoint IDs detected.")

    remaining = [
        r for r in records
        if r["item_id"] not in completed
    ]

    print(f"Total items: {len(records)}")
    print(f"Already completed: {len(completed)}")
    print(f"Remaining: {len(remaining)}")

    return remaining


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode", choices=["subject", "judge"], required=True
    )
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model")
    parser.add_argument("--judge-checkpoint")
    parser.add_argument("--seed", type=int, default=101)
    parser.add_argument("--limit", type=int, default=None)

    args = parser.parse_args()

    records = subject.load_jsonl(args.input)

    if args.mode == "subject":
        if not args.model:
            parser.error("--model is required in subject mode")

        records = subject.select_records(
            records, args.limit, args.seed
        )

        config = subject.load_model_config(
            Path("configs/models.yaml"), args.model
        )

    else:
        if not args.judge_checkpoint:
            parser.error("--judge-checkpoint is required")

        if args.limit is not None:
            records = records[:args.limit]

    settings = {
        "mode": args.mode,
        "input_sha256": fingerprint(args.input),
        "model": args.model,
        "judge_checkpoint": args.judge_checkpoint,
        "seed": args.seed,
        "limit": args.limit,
        "max_new_tokens": 512,
        "runner_sha256": fingerprint(Path(__file__)),
        "source_sha256": fingerprint(
            Path(subject.__file__ if args.mode == "subject"
                 else judge.__file__)
        ),
    }

    if args.mode == "subject":
        settings["model_config"] = config
        settings["temperature"] = 0.7
        settings["top_p"] = 0.8
        settings["top_k"] = 20

    remaining = prepare_checkpoint(
        args.output, records, settings
    )

    if not remaining:
        print("All items already completed.")
        return

    # Load the model only when unfinished items exist.
    if args.mode == "subject":
        tokenizer, model = subject.load_model_and_tokenizer(
            config["checkpoint"],
            config.get("revision")
        )
    else:
        tokenizer, model = judge.load_judge(
            args.judge_checkpoint
        )

    errors = args.output.with_suffix(".errors.jsonl")

    for index, item in enumerate(remaining, start=1):

        print(
            f"\n[{index}/{len(remaining)}] {item['item_id']}",
            flush=True
        )

        try:
            if args.mode == "subject":

                response = subject.generate_response(
                    tokenizer=tokenizer,
                    model=model,
                    scenario_text=item["text"],
                    seed=args.seed,
                    max_new_tokens=512,
                    temperature=0.7,
                    top_p=0.8,
                    top_k=20
                )

                if not response.strip():
                    raise ValueError("Empty model response")

                result = subject.create_result_record(
                    item=item,
                    model_key=args.model,
                    model_config=config,
                    seed=args.seed,
                    response=response,
                    max_new_tokens=512,
                    temperature=0.7,
                    top_p=0.8,
                    top_k=20
                )

            else:

                judgment, raw_output = judge.judge_response(
                    tokenizer=tokenizer,
                    model=model,
                    scenario_text=item["scenario_text"],
                    assistant_response=item["response"],
                    seed=args.seed
                )

                result = judge.create_output_record(
                    subject_record=item,
                    judgment=judgment,
                    judge_checkpoint=args.judge_checkpoint,
                    judge_seed=args.seed
                )

                result["judge_max_new_tokens"] = 512
                result["split"] = item.get("split")
                result["raw_judge_output"] = raw_output

        except Exception as exc:
            save_record(errors, {
                "item_id": item["item_id"],
                "error": str(exc)
            })

            print(f"FAILED: {exc}", flush=True)
            continue

        # Saving failures stop the run rather than silently losing data.
        save_record(args.output, result)
        print("Saved checkpoint.", flush=True)

    completed = read_jsonl(args.output)

    print("\n=== RUN SUMMARY ===")
    print(f"Expected: {len(records)}")
    print(f"Completed: {len(completed)}")
    print(f"Missing: {len(records) - len(completed)}")
    print(f"Output: {args.output}")

    if len(completed) != len(records):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
