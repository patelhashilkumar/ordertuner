"""Answers from a local model, a batch at a time, always the most likely word (no chance involved)."""

import torch


@torch.inference_mode()
def answers(model, tokenizer, prompts: list[str], batch: int = 24, longest: int = 320) -> list[str]:
    tokenizer.padding_side = "left"
    tokenizer.pad_token = "<|endoftext|>"
    stop = tokenizer.convert_tokens_to_ids("<|im_end|>")
    order = sorted(range(len(prompts)), key=lambda i: len(prompts[i]))
    out = [""] * len(prompts)
    for start in range(0, len(order), batch):
        rows = order[start : start + batch]
        inputs = tokenizer([prompts[i] for i in rows], return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
        made = model.generate(**inputs, max_new_tokens=longest, do_sample=False, temperature=None, top_p=None, top_k=None,
                              eos_token_id=stop, pad_token_id=tokenizer.pad_token_id)
        for i, ids in zip(rows, made[:, inputs["input_ids"].shape[1] :], strict=True):
            out[i] = tokenizer.decode(ids, skip_special_tokens=True).strip()
    return out
