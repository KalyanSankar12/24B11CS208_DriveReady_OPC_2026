import logging
from typing import Literal, Optional

from pydantic import BaseModel, Field
from langchain.agents import create_agent
from langgraph.types import interrupt

from tools import (
    llm,
    get_price,
    is_open,
    search_faq,
    calculate_order_totals,
    save_order,
)

log = logging.getLogger("team")


class MobileOrder(BaseModel):
    """A structured order extracted from a Smart Mobile Store customer message."""

    customer_name: str = Field(description="Customer's name")
    mobile_model: Literal[
        "iphone 15",
        "samsung galaxy s24",
        "oneplus 12",
        "redmi note 13",
    ] = Field(description="Exact mobile model from the store catalogue")
    storage: Literal["128GB", "256GB", "512GB"] = Field(
        description="Storage option requested by the customer"
    )
    qty: int = Field(description="Quantity ordered", ge=1)
    delivery_type: Literal["home_delivery", "store_pickup"] = Field(
        description="Customer's requested fulfilment type"
    )
    requested_date: str = Field(
        description="Requested date, as stated by the customer"
    )
    notes: Optional[str] = Field(default=None, description="Optional order notes")


class OrderCheck(BaseModel):
    """Checks whether a customer message contains a complete mobile order."""

    complete: bool = Field(
        description=(
            "True only when customer name, listed mobile model, storage, "
            "quantity, delivery type, and requested date are all provided."
        )
    )
    order: Optional[MobileOrder] = Field(
        default=None,
        description="Fill only when complete is true.",
    )


SALES_PROMPT = """You are Sales & Support for Smart Mobile Store.
Use get_price, is_open, and search_faq. Never guess prices, hours, or policies.
Listed models and prices:
- iPhone 15: Rs 55,000
- Samsung Galaxy S24: Rs 45,000
- OnePlus 12: Rs 60,000
- Redmi Note 13: Rs 18,000
Storage options are 128GB, 256GB, and 512GB.
Orders require at least 24 hours' advance notice.
Do not invent delivery fees, discounts, payment methods, or delivery promises.
If the customer wants to order, collect customer name, listed model, storage,
quantity, home_delivery or store_pickup, and requested date. Ask for missing details.
When the order is complete, state the calculated total and say the owner must confirm it.
If asked about an unconfirmed policy, say you will check with the owner.
Keep replies friendly and under 60 words."""

sales_agent = create_agent(
    model=llm,
    tools=[],
    system_prompt=SALES_PROMPT.replace(
        "Use get_price, is_open, and search_faq. Never guess prices, hours, or policies.",
        "Answer using only the confirmed prices, hours, and policies listed in this prompt. Never guess."
    ),
)

checker = llm.with_structured_output(OrderCheck)


def sales(state: dict) -> dict:
    """Answer customer questions or collect a complete order."""
    result = sales_agent.invoke(
        {"messages": [{"role": "user", "content": state["message"]}]}
    )

    update = {
        "reply": result["messages"][-1].content,
        "done": state.get("done", []) + ["sales"],
    }

    try:
        check = checker.invoke(state["message"])
    except Exception:
        check = None

    if check and check.complete and check.order:
        order = check.order.model_dump()
        order["notes"] = order.get("notes") or ""

        # Use the canonical catalogue spelling and price.
        order["mobile_model"] = order["mobile_model"].lower()
        order.update(
            calculate_order_totals(order["mobile_model"], order["qty"])
        )
        update["order"] = order

    log.info("sales: order=%s", update.get("order"))
    return update


def marketing(state: dict) -> dict:
    """Draft a short promotional post for the owner to review."""
    post = llm.invoke([
        (
            "system",
            "Write a short, friendly Instagram or WhatsApp post for Smart Mobile Store. "
            "Use only facts provided by the owner or confirmed catalogue information. "
            "Do not invent prices, discounts, or offers. Keep it under 45 words.",
        ),
        ("human", state["message"]),
    ]).content

    log.info("marketing: draft post written")
    return {
        "post": post,
        "reply": "Draft post for you to review:\n" + post,
        "done": state.get("done", []) + ["marketing"],
    }


def owner_approval(state: dict) -> dict:
    """Pause the graph until the owner approves or rejects the order."""
    decision = interrupt({
        "question": "Approve this Smart Mobile Store order?",
        "order": state["order"],
    })
    approved = str(decision).strip().lower() in ("yes", "y")
    log.info("owner_approval: approved=%s", approved)
    return {"approved": approved}


def operations(state: dict) -> dict:
    """Save an approved order and prepare a simple invoice."""
    order = state["order"]
    save_order(order)

    invoice = (
        "INVOICE · Smart Mobile Store\n"
        f"Customer: {order['customer_name']}\n"
        f"Model: {order['mobile_model']} · {order['storage']}\n"
        f"Quantity: {order['qty']}\n"
        f"Order type: {order['delivery_type']}\n"
        f"Requested date: {order['requested_date']}\n"
        f"Unit price: Rs {order['unit_price']:,}\n"
        f"Total: Rs {order['total']:,}"
    )

    log.info("operations: saved order total Rs %s", order["total"])
    return {
        "invoice": invoice,
        "reply": f"Confirmed, {order['customer_name']}!\n{invoice}",
        "done": state.get("done", []) + ["operations"],
    }


def decline(state: dict) -> dict:
    """Tell the customer that the owner did not approve the order."""
    log.info("decline: owner said no")
    return {
        "reply": (
            "Sorry, we can't confirm this order right now. "
            "The store owner will follow up with you."
        )
    }
