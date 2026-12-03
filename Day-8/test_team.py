import csv
import os
import uuid

from langgraph.types import Command
from team import graph

DATA_CSV = "data/orders.csv"


def row_count():
    if not os.path.exists(DATA_CSV):
        return 0
    with open(DATA_CSV, encoding="utf-8") as file:
        return sum(1 for _ in csv.DictReader(file))


def test_customer_question():
    before = row_count()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = graph.invoke({
        "message": "What are your store opening hours?",
        "done": [],
    }, config)

    assert "__interrupt__" not in result
    assert result.get("reply")
    assert row_count() == before
    print("PASS: customer question answered without creating an order.")


def test_order_approved():
    before = row_count()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = graph.invoke({
        "message": (
            "I'm Ravi. I want 1 iPhone 15, 128GB, for store pickup "
            "on 24 December."
        ),
        "done": [],
    }, config)

    assert "__interrupt__" in result, "Expected owner approval pause."
    result = graph.invoke(Command(resume="yes"), config)

    assert "INVOICE" in result.get("reply", "")
    assert row_count() == before + 1
    print("PASS: approved order saved and invoice generated.")


def test_order_rejected():
    before = row_count()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = graph.invoke({
        "message": (
            "I'm Priya. I want 2 Redmi Note 13 phones, 256GB, "
            "for store pickup on 25 December."
        ),
        "done": [],
    }, config)

    assert "__interrupt__" in result, "Expected owner approval pause."
    result = graph.invoke(Command(resume="no"), config)

    assert "can't confirm" in result.get("reply", "").lower()
    assert row_count() == before
    print("PASS: rejected order was not saved.")


def test_owner_marketing_request():
    before = row_count()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = graph.invoke({
        "message": "Owner: Write a short post introducing our available phones.",
        "done": [],
    }, config)

    assert "__interrupt__" not in result
    assert result.get("post")
    assert row_count() == before
    print("PASS: marketing draft created without saving an order.")


if __name__ == "__main__":
    tests = [
        test_customer_question,
        test_order_approved,
        test_order_rejected,
        test_owner_marketing_request,
    ]

    passed = 0
    for test in tests:
        print(f"\nRunning {test.__name__}...")
        test()
        passed += 1

    print(f"\n{passed}/{len(tests)} tests passed.")
