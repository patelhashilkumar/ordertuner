import json
import random
import re
from pathlib import Path

from data.make import FIX, FRAMES, STOP, Maker, catalogue, make, misspell, near, others
from eval.score import parse, score

PARTS = {p: [json.loads(x) for x in Path(f"data/{p}.jsonl").read_text(encoding="utf-8").splitlines()] for p in ("train", "validation", "test")}
HAND = [json.loads(x) for x in Path("data/hard.jsonl").read_text(encoding="utf-8").splitlines()]


def test_no_test_message_or_near_copy_is_in_training():
    train = {near(r["text"]) for r in PARTS["train"]}
    for row in [*PARTS["test"], *PARTS["validation"], *HAND]:
        assert near(row["text"]) not in train


def test_new_products_and_kept_out_spellings_never_appear_in_training():
    text = "\n".join(r["text"].lower() for r in PARTS["train"])
    names = {i["name"] for r in PARTS["train"] for i in r["order"]["items"]}
    for product in catalogue():
        if product["new"]:
            assert product["name"] not in names
            assert product["name"] not in text
    assert not re.search(r"\b(aatta|kolget|shakkar)\b", text)


def test_every_label_is_a_valid_order_that_scores_full_marks():
    for row in [*PARTS["train"], *PARTS["test"], *HAND]:
        text = json.dumps(row["order"], ensure_ascii=False)
        assert parse(text) is not None, row
        assert score(text, row["order"])["exact"] == 1


def test_the_data_can_be_made_again():
    assert make("test", 3, set())[:50] == PARTS["test"][:50]


def test_items_with_only_spaces_between_them_can_be_told_apart():
    """Without a comma or a joining word, every item needs an amount."""
    maker = Maker("train", 5)
    for _ in range(3000):
        row = maker.message()
        many = len(row["order"]["items"]) + len(row["order"]["unclear"]) > 1
        if many and not re.search(r",|\n|\+| aur | and | ane | और | અને ", row["text"].lower()):
            assert all(i["qty"] for i in row["order"]["items"]), row


def test_misspellings_never_give_away_a_test_spelling_or_another_product():
    rng, products = random.Random(0), catalogue()
    kept_out = {w for p in products for w in p["test"]["latin"] if not p["new"] and w not in p["train"]["latin"]}
    made = {misspell(w, rng, kept_out) for p in products for w in p["train"]["latin"] for _ in range(40)}
    assert not made & kept_out
    assert len(made) > 1000


def test_validation_uses_its_own_patterns_and_its_own_other_products():
    for table in (FRAMES, FIX, STOP):
        for script in ("latin", "hindi", "gujarati"):
            used = [set(table[part][script]) for part in ("train", "validation", "test")]
            assert not (used[0] & used[1] or used[0] & used[2] or used[1] & used[2])
    assert not set(Maker("train", 1).others) & set(Maker("validation", 1).others)
    assert not {p["name"] for p in catalogue()} & set(others())
