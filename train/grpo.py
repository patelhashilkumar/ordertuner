"""An experiment: reinforcement learning on top of the tuned model. It is kept only if it wins on validation.

python -m train.grpo        about 25 minutes on a 6 GB laptop GPU
"""

import argparse
import json
from pathlib import Path

import torch
from datasets import Dataset
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, set_seed
from trl import GRPOConfig, GRPOTrainer

from eval.run import read
from eval.score import score, total
from train.generate import answers
from train.prompt import MODEL, tuned
from train.reward import reward

START, RUN = Path("train/runs/sft"), Path("train/runs/grpo")


def check(model, tokenizer) -> dict:
    rows = read("validation")
    with torch.autocast("cuda", torch.bfloat16):
        said = answers(model, tokenizer, [tuned(r["text"]) for r in rows])
    return total([score(a, r["order"]) for a, r in zip(said, rows, strict=True)])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=60)
    args = parser.parse_args()
    set_seed(7)
    torch.cuda.set_per_process_memory_fraction(0.9)  # fail loudly in place of a silent, tenfold slowdown
    tokenizer = AutoTokenizer.from_pretrained(MODEL)
    tokenizer.padding_side = "left"
    base = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16, attn_implementation="sdpa").to("cuda")
    model = PeftModel.from_pretrained(base, START, is_trainable=True)
    before = check(model.eval(), tokenizer)
    print("before", before, flush=True)

    rows = read("train")
    data = Dataset.from_list([{"prompt": tuned(r["text"]), "want": json.dumps(r["order"], ensure_ascii=False)} for r in rows]).shuffle(seed=7)

    def judge(completions, want, **_):
        return [reward(c.strip(), json.loads(w)) for c, w in zip(completions, want, strict=True)]

    settings = GRPOConfig(output_dir=str(RUN / "trainer"), max_steps=args.steps, per_device_train_batch_size=4, gradient_accumulation_steps=4, num_generations=4,
                          learning_rate=2e-5, max_completion_length=260, temperature=0.9, bf16=True, logging_steps=2, save_strategy="no",
                          report_to=[], beta=0.0, seed=7, max_grad_norm=0.5, disable_tqdm=True)
    trainer = GRPOTrainer(model=model, processing_class=tokenizer, reward_funcs=judge, args=settings, train_dataset=data)
    trainer.train()
    after = check(trainer.model.eval(), tokenizer)
    print("after", after, flush=True)
    trainer.model.save_pretrained(RUN)
    kept = after["exact_orders"] > before["exact_orders"]
    out = {"steps": args.steps, "validation_before": before, "validation_after": after, "kept": kept,
           "mean_reward": [round(x["rewards/judge/mean"], 3) for x in trainer.state.log_history if "rewards/judge/mean" in x]}
    Path("results/grpo-experiment.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
