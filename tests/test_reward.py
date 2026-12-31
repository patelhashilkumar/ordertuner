import json

from train.prompt import dump, tuned
from train.reward import reward

ATTA = {"name": "atta", "qty": 1, "unit": "kg", "action": "add"}
MILK = {"name": "milk", "qty": 2, "unit": "l", "action": "add"}
WANT = {"items": [ATTA, MILK], "unclear": []}


def say(*items, unclear=()):
    return json.dumps({"items": list(items), "unclear": list(unclear)})


def test_only_the_right_answer_gets_full_marks():
    assert reward(say(MILK, ATTA), WANT) == 1
    assert reward(say(ATTA), WANT) < 0.5


def test_cheating_does_not_pay():
    honest = reward(say(ATTA, {**MILK, "qty": 3}), WANT)
    assert reward(say(), WANT) == 0  # an empty list
    assert reward(say(ATTA, ATTA, MILK, MILK), WANT) < honest  # everything twice
    assert reward(say(ATTA, *[{**MILK, "qty": q} for q in range(1, 9)]), WANT) <= honest  # guessing every amount gains nothing
    assert reward(say(ATTA, MILK, unclear=["anything"]), WANT) <= 0.5  # hiding behind "unclear"
    assert reward("Here you go: " + say(ATTA, MILK), WANT) == 0  # extra text
    assert reward(say(ATTA, MILK) + say(ATTA, MILK), WANT) == 0


def test_the_prompt_and_answer_texts():
    assert tuned("hi") == "<|im_start|>user\nhi<|im_end|>\n<|im_start|>assistant\n"
    assert dump({"items": [], "unclear": ["२ किलो"]}) == '{"items":[],"unclear":["२ किलो"]}'


def test_an_empty_list_earns_nothing_for_an_unclear_message():
    want = {"items": [], "unclear": ["2-3 kilo tamatar"]}
    assert reward(say(), want) == 0
    assert reward(say(unclear=["k"]), want) == 0
    assert reward(say(unclear=["2-3 kilo tamatar"]), want) == 1
