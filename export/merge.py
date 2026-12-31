"""Puts the LoRA changes into the full model. python -m export.merge train/runs/sft export/out/merged"""

import sys

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

from train.prompt import MODEL


def main(adapter: str, out: str) -> None:
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float32)
    PeftModel.from_pretrained(model, adapter).merge_and_unload().save_pretrained(out)
    AutoTokenizer.from_pretrained(MODEL).save_pretrained(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
