import json

import pytest

from baselines.rules import rules
from eval.score import score


def a(name, qty=None, unit=None, action="add"):
    return {"name": name, "qty": qty, "unit": unit, "action": action}


@pytest.mark.parametrize(("text", "items", "unclear"), [
    ("aadha kilo paneer, dahi 500 gram", [a("paneer", 0.5, "kg"), a("curd", 500, "g")], []),
    ("chini 2 kilo nahi 3 kilo", [a("sugar", 3, "kg")], []),
    ("दूध मत भेजना और आटा ५ किलो", [a("milk", action="remove"), a("atta", 5, "kg")], []),
    ("2-3 kilo aloo", [], ["2-3 kilo aloo"]),
    ("namaste", [], []),
])
def test_rules(text, items, unclear):
    assert score(json.dumps(rules(text)), {"items": items, "unclear": unclear})["exact"] == 1
