import json

from eval.score import score, total


def item(name, qty=1.0, unit="kg", action="add"):
    return {"name": name, "qty": qty, "unit": unit, "action": action}


def order(*items, unclear=()):
    return {"items": list(items), "unclear": list(unclear)}


def exact(answer, want):
    return score(json.dumps(answer), want)["exact"]


def test_item_order_and_equal_amounts_do_not_matter():
    want = order(item("atta", 1), item("milk", 0.5, "l"), item("egg", 1, "dozen"))
    assert exact(order(item("egg", 12, "piece"), item("Milk ", 500, "ml"), item("atta", 1000, "g")), want)


def test_the_same_item_twice_is_added_up():
    assert exact(order(item("atta", 1), item("atta", 2)), order(item("atta", 3)))
    assert not exact(order(item("atta", 1)), order(item("atta", 1), item("atta", 1)))


def test_wrong_answers_are_wrong():
    want = order(item("atta", 1))
    for bad in (order(item("atta", 2)), order(item("rice", 1)), order(item("atta", 1, "packet")), order(item("atta", 1, "kg", "remove")),
                order(item("atta", 1), item("rice")), order(), order(item("atta", None)), order(item("atta"), unclear=["x"])):
        assert not exact(bad, want)


def test_broken_answers_score_nothing():
    want = order(item("atta", 1))
    good = json.dumps(want)
    for bad in ("", "sure! " + good, good + good, '{"items": []}', good.replace('"add"', '"buy"'), good.replace("1", '"1"', 1), "[]",
                good.replace("1", "-1", 1), good.replace("1", "true", 1), "null"):
        assert score(bad, want) == {"exact": 0, "valid": 0, "hit": 0, "extra": 0, "missed": 1}


def test_unclear_parts_may_be_quoted_shorter_but_not_left_out():
    want = order(unclear=["2-3 kilo aloo"])
    assert exact(order(unclear=["2-3 kilo"]), want)
    assert not exact(order(), want)
    assert not exact(order(unclear=["2-3 kilo aloo", "aur"]), want)


def test_no_order_is_a_right_answer_when_nothing_was_ordered():
    assert exact(order(), order())


def test_totals():
    want = order(item("atta", 1), item("rice", 2))
    rows = [score(json.dumps(want), want), score(json.dumps(order(item("atta", 1), item("dal"))), want), score("broken", want)]
    assert total(rows) == {"exact_orders": 0.3333, "item_f1": 0.6, "valid_json": 0.6667, "messages": 3}


def test_a_scrap_of_text_is_not_a_quote():
    want = order(unclear=["2-3 kilo chilli powder"])
    assert exact(order(unclear=["2-3 kilo"]), want)
    for scrap in ("k", "2", "2-", "kilo", "chilli powder", "2-3 kilo chilli powder " * 3):
        assert not exact(order(unclear=[scrap]), want)
    assert not exact(order(unclear=["2-3 kilo", "2-3 kilo"]), want)
