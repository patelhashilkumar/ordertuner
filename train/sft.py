"""Supervised tuning with LoRA. python -m train.sft        about 25 minutes on a 6 GB laptop GPU"""

import argparse
import json
import random
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, set_seed

from eval.run import read
from eval.score import score, total
from train.generate import answers
from train.prompt import END, MODEL, dump, tuned

RUN = Path("train/runs/sft")
TOKENS_AT_ONCE = 900  # one step is split into parts of about this size, so that long messages fit too
SETTINGS = {"seed": 7, "epochs": 1, "batch": 16, "learning_rate": 3e-4, "rank": 16, "warmup": 60}


def batches(rows: list[tuple[list[int], int]], size: int, rng: random.Random):
    """Messages of about the same length together, in a random order."""
    order = sorted(range(len(rows)), key=lambda i: (len(rows[i][0]) + rng.random() * 12))
    groups = [order[i : i + size] for i in range(0, len(order) - size + 1, size)]
    rng.shuffle(groups)
    for group in groups:
        longest = max(len(rows[i][0]) for i in group)
        ids = torch.zeros(size, longest, dtype=torch.long)
        labels, mask = torch.full((size, longest), -100), torch.zeros(size, longest, dtype=torch.long)
        for r, i in enumerate(group):
            tokens, start = rows[i]
            ids[r, : len(tokens)], mask[r, : len(tokens)] = torch.tensor(tokens), 1
            labels[r, start : len(tokens)] = torch.tensor(tokens[start:])  # only the answer is learned
        yield ids, mask, labels


def answer_loss(model, ids: torch.Tensor, mask: torch.Tensor, labels: torch.Tensor) -> torch.Tensor:
    """Scores only the places that belong to the answer. Scoring all of them, 150,000 words each, does not fit in 6 GB."""
    causal = model.get_base_model()
    hidden = causal.model(input_ids=ids, attention_mask=mask, use_cache=False).last_hidden_state[:, :-1]
    wanted = labels[:, 1:]
    here = wanted != -100
    return torch.nn.functional.cross_entropy(causal.lm_head(hidden[here]).float(), wanted[here], reduction="sum")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=0, help="stop early, to test the path")
    parser.add_argument("--out", type=Path, default=RUN)
    args = parser.parse_args()
    set_seed(SETTINGS["seed"])
    # Without this, Windows quietly moves work into ordinary memory when the card is full, and it gets ten times slower.
    torch.cuda.set_per_process_memory_fraction(0.9)
    rng = random.Random(SETTINGS["seed"])
    tokenizer = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16, attn_implementation="sdpa").to("cuda")
    model = get_peft_model(model, LoraConfig(r=SETTINGS["rank"], lora_alpha=SETTINGS["rank"] * 2, lora_dropout=0.05, task_type="CAUSAL_LM",
                                             target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    for p in model.parameters():
        if p.requires_grad:
            p.data = p.data.float()

    rows = []
    for row in read("train"):
        prompt = tokenizer(tuned(row["text"]), add_special_tokens=False)["input_ids"]
        rows.append((prompt + tokenizer(dump(row["order"]) + END, add_special_tokens=False)["input_ids"], len(prompt)))
    steps = args.steps or len(rows) // SETTINGS["batch"] * SETTINGS["epochs"]
    adam = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=SETTINGS["learning_rate"], weight_decay=0.01)
    plan = torch.optim.lr_scheduler.LambdaLR(adam, lambda s: min(1, (s + 1) / SETTINGS["warmup"]) * max(0.02, 1 - s / steps))
    check, best, step, log, started = read("validation"), -1.0, 0, [], time.time()
    while step < steps:
        model.train()
        for ids, mask, labels in batches(rows, SETTINGS["batch"], rng):
            loss = 0.0
            answers_in_all = int((labels != -100).sum())
            for part in torch.arange(len(ids)).split(max(1, TOKENS_AT_ONCE // ids.shape[1])):
                with torch.autocast("cuda", torch.bfloat16):
                    share = answer_loss(model, ids[part].cuda(), mask[part].cuda(), labels[part].cuda()) / answers_in_all
                share.backward()
                loss += share.item()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            adam.step()
            plan.step()
            adam.zero_grad(set_to_none=True)
            step += 1
            if step % 50 == 0:
                print(f"step {step}/{steps} loss {loss:.4f} {time.time() - started:.0f}s {torch.cuda.max_memory_allocated() / 1e9:.1f} GB", flush=True)
            if step >= steps:
                break
        model.eval()
        with torch.autocast("cuda", torch.bfloat16):
            said = answers(model, tokenizer, [tuned(r["text"]) for r in check[: 40 if args.steps else None]])
        result = total([score(a, r["order"]) for a, r in zip(said, check, strict=False)])
        log.append({"step": step, "minutes": round((time.time() - started) / 60, 1), **result})
        print(log[-1], flush=True)
        if result["exact_orders"] > best:
            best = result["exact_orders"]
            model.save_pretrained(args.out)
            tokenizer.save_pretrained(args.out)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "log.json").write_text(json.dumps({"settings": SETTINGS, "validation": log}, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
