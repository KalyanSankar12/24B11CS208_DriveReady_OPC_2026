
import uuid

from langgraph.types import Command
from graph import graph


def run():
    print("\nSmart Mobile Store - Order Approval System")
    print("Type 'quit' to exit.\n")

    while True:
        message = input("Customer: ").strip()

        if message.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        if not message:
            print("Bot: Please enter your order details.\n")
            continue

        config = {
            "configurable": {
                "thread_id": str(uuid.uuid4())
            }
        }

        try:
            result = graph.invoke(
                {"message": message},
                config
            )

            # Check whether the graph is waiting for owner approval
            if "__interrupt__" in result:
                payload = result["__interrupt__"][0].value
                order = payload["order"]

                print("\nOWNER - Approve this order?")
                print(
                    f"Customer: {order['customer_name']}\n"
                    f"Model: {order['mobile_model']}\n"
                    f"Quantity: {order['qty']}\n"
                    f"Storage: {order['storage']}\n"
                    f"Delivery: {order['delivery_type']}\n"
                    f"Requested date: {order['delivery_date']}\n"
                    f"Total: ₹{order['total']:.0f}"
                )

                answer = input("\nOwner (yes/no): ").strip()

                result = graph.invoke(
                    Command(resume=answer),
                    config
                )

            print(f"\nBot: {result.get('reply', 'Request processed.')}\n")

        except Exception as exc:
            print(
                "\nBot: Sorry, I couldn't process that order.\n"
                "Please include your name, mobile model, quantity, "
                "storage, delivery/pickup choice, and requested date."
            )
            print(f"Error: {exc}\n")


if __name__ == "__main__":
    run()
