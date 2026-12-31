"""Scores the untrained and the tuned model on this computer. python -m eval.local untrained|supervised|grpo"""

import sys

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

from eval.run import evaluate
from train.generate import answers
from train.prompt import MODEL, tuned, with_examples


def main(which: str) -> None:
    tokenizer = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.bfloat16, attn_implementation="sdpa").to("cuda")
    if which == "untrained":
        def ask(texts: list[str]) -> list[str]:
            prompts = [tokenizer.apply_chat_template(with_examples(t), tokenize=False, add_generation_prompt=True, enable_thinking=False) for t in texts]
            return answers(model, tokenizer, prompts, batch=8)
        note = f"{MODEL} with instructions, the shop's product names and four examples in the prompt"
    else:
        model = PeftModel.from_pretrained(model, f"train/runs/{'sft' if which == 'supervised' else 'grpo'}").merge_and_unload()

        def ask(texts: list[str]) -> list[str]:
            return answers(model, tokenizer, [tuned(t) for t in texts])
        note = f"{MODEL} after tuning, no instructions in the prompt"
    evaluate(which, ask, note=note)


if __name__ == "__main__":
    main(sys.argv[1])
