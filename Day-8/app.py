import logging
import uuid

from langgraph.types import Command
from langgraph.errors import GraphRecursionError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(message)s",
    handlers=[
        logging.FileHandler("team.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

from team import graph


def run():
    print("Smart Mobile Store – AI Workforce")
    print("Enter a customer message, or start with 'Owner:' for a marketing request.")
    print("Type 'quit' to stop.\n")

    while True:
        message = input("\n> ").strip()

        if message.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        config = {
            "configurable": {"thread_id": str(uuid.uuid4())},
            "recursion_limit": 15,
        }

        try:
            result = graph.invoke({"message": message, "done": []}, config)

            if "__interrupt__" in result:
                order = result["__interrupt__"][0].value["order"]

                print(
                    "\nOWNER, approve this order?\n"
                    f"{order['customer_name']} · {order['qty']} × "
                    f"{order['mobile_model']} · {order['storage']} · "
                    f"{order['delivery_type']} · {order['requested_date']} · "
                    f"Rs {order['total']:,}"
                )

                answer = input("yes / no: ").strip()
                result = graph.invoke(Command(resume=answer), config)

            print("Bot:", result.get("reply", "The request has been handled."))

        except GraphRecursionError:
            print("Bot: Sorry, that took longer than expected. Please try again.")
        except Exception:
            logging.getLogger("team").exception("error")
            print("Bot: Sorry, something went wrong. Please try again.")


if __name__ == "__main__":
    run()
