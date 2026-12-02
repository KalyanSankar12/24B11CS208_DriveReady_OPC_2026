import csv
import os
import uuid
import sys

from langgraph.types import Command
from graph import graph


DATA_CSV = "data/orders.csv"


def row_count() -> int:
    if not os.path.exists(DATA_CSV):
        return 0

    with open(DATA_CSV, newline="", encoding="utf-8") as file:
        return sum(1 for _ in csv.DictReader(file))


def invoke_with_approval(message: str, owner_answer: str):
    config = {
        "configurable": {
            "thread_id": str(uuid.uuid4())
        }
    }

    result = graph.invoke({"message": message}, config)

    if "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        order = payload["order"]

        print(f"  Owner approval requested: {payload['question']}")
        print(
            f"  Order: {order['customer_name']} · "
            f"{order['qty']} × {order['mobile_model']} · "
            f"{order['storage']} · Total ₹{order['total']:.0f}"
        )

        result = graph.invoke(Command(resume=owner_answer), config)

    return result


def test_yes_path():
    before = row_count()

    result = invoke_with_approval(
        "I'm Ravi. Please order 2 iPhone 15 phones, 128GB, "
        "for home delivery on 24 December.",
        "yes",
    )

    after = row_count()

    assert result["reply"].startswith("Order confirmed"), result["reply"]
    assert after == before + 1, f"Expected one new row; got {after - before}"

    print(f"  Reply: {result['reply']}")
    print(f"  CSV rows: {after}")


def test_no_path():
    before = row_count()

    result = invoke_with_approval(
        "I'm Priya. I want 1 Samsung Galaxy S24, 256GB, "
        "for store pickup on Friday.",
        "no",
    )

    after = row_count()

    assert "can't confirm" in result["reply"].lower(), result["reply"]
    assert after == before, f"Expected no new rows; got {after - before}"

    print(f"  Reply: {result['reply']}")
    print(f"  CSV rows unchanged: {after}")


def test_invalid_item():
    before = row_count()

    config = {
        "configurable": {
            "thread_id": str(uuid.uuid4())
        }
    }

    try:
        result = graph.invoke(
            {
                "message": (
                    "I'm Kiran. I want 2 scientific calculators "
                    "for home delivery on Friday."
                )
            },
            config,
        )

        if "__interrupt__" in result:
            raise AssertionError(
                "Invalid item reached owner approval."
            )

        raise AssertionError(
            "Expected structured extraction to reject the invalid item."
        )

    except AssertionError:
        raise
    except Exception as exc:
        print(f"  Invalid item rejected: {type(exc).__name__}")

    after = row_count()
    assert after == before, "CSV changed for an invalid item."

    print("  No order was saved.")


TESTS = [
    ("YES path – order saved", test_yes_path),
    ("NO path – nothing saved", test_no_path),
    ("Invalid item – rejected", test_invalid_item),
]


def main():
    passed = 0
    failed = 0

    print("=" * 55)
    print("Smart Mobile Store – Day 7 Tests")
    print("=" * 55)

    for name, test in TESTS:
        print(f"\n[TEST] {name}")

        try:
            test()
            print("  PASS")
            passed += 1
        except Exception as exc:
            print(f"  FAIL: {exc}")
            failed += 1

    print("\n" + "=" * 55)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 55)

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
