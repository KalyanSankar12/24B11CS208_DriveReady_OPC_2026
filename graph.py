
from typing import Literal, Optional
from typing_extensions import TypedDict

from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt

from tools import llm, calculate_order_totals, save_order


# 1. Order structure
class MobileOrder(BaseModel):

    customer_name: str = Field(
        description="Customer's name"
    )

    mobile_model: Literal[
        "iPhone 15",
        "Samsung Galaxy S24",
        "OnePlus 12",
        "Redmi Note 13",
    ] = Field(
        description="Exact mobile model from the store catalogue"
    )

    qty: int = Field(
        description="Number of phones ordered",
        ge=1
    )

    storage: Literal[
        "128GB",
        "256GB",
        "512GB"
    ] = Field(
        description="Requested storage variant"
    )

    delivery_type: Literal[
        "home_delivery",
        "store_pickup"
    ] = Field(
        description="Home delivery or store pickup"
    )

    delivery_date: str = Field(
        description="Requested date as stated by the customer"
    )

    notes: Optional[str] = Field(
        default=None,
        description="Optional customer notes"
    )


# 2. Graph state
class SmartMobileStoreState(TypedDict, total=False):
    message: str
    order: dict
    approved: bool
    reply: str


# 3. Structured output extractor
extractor = llm.with_structured_output(MobileOrder)


# 4. Sales node
def sales(state: SmartMobileStoreState) -> dict:

    message = state["message"].strip().lower()

    greetings = [
        "hi",
        "hello",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
    ]

    if message in greetings:
        return {
            "reply": (
                "Hello! Welcome to Smart Mobile Store. "
                "Which mobile would you like to order?"
            )
        }

    # Extract order details from customer message
    order = extractor.invoke(state["message"])

    # Calculate order total
    totals = calculate_order_totals(
        order.mobile_model,
        order.qty,
        order.delivery_type,
    )

    return {
        "order": {
            **order.model_dump(),
            "notes": order.notes or "",
            **totals,
        }
    }


# 5. Owner approval node
def owner_approval(state: SmartMobileStoreState) -> dict:

    decision = interrupt({
        "question": "Approve this Smart Mobile Store order?",
        "order": state["order"],
    })

    approved = (
        str(decision).strip().lower()
        in ("yes", "y")
    )

    return {
        "approved": approved
    }


# 6. Operations node
def operations(state: SmartMobileStoreState) -> dict:

    order = state["order"]

    # Save only after owner approval
    save_order(order)

    return {
        "reply": (
            f"Order confirmed, {order['customer_name']}! "
            f"{order['qty']} x {order['mobile_model']} "
            f"({order['storage']}, {order['delivery_type']}). "
            f"Requested date: {order['delivery_date']}. "
            f"Total: ₹{order['total']:.0f}. "
            f"Discount: ₹{order['discount']:.0f}; "
            f"delivery fee: ₹{order['delivery_fee']:.0f}. "
            "The store will confirm delivery arrangements."
        )
    }


# 7. Decline node
def decline(state: SmartMobileStoreState) -> dict:

    return {
        "reply": (
            "Sorry, we can't confirm this order right now. "
            "The store owner will follow up with you."
        )
    }


# 8. Routing after sales
def after_sales(state: SmartMobileStoreState) -> str:

    # Greetings do not contain an order
    if "order" not in state:
        return "end"

    return "owner_approval"


# 9. Routing after owner decision
def after_approval(state: SmartMobileStoreState) -> str:

    if state.get("approved"):
        return "operations"

    return "decline"


# 10. Build graph
builder = StateGraph(SmartMobileStoreState)

builder.add_node("sales", sales)
builder.add_node("owner_approval", owner_approval)
builder.add_node("operations", operations)
builder.add_node("decline", decline)

builder.add_edge(START, "sales")

builder.add_conditional_edges(
    "sales",
    after_sales,
    {
        "owner_approval": "owner_approval",
        "end": END,
    }
)

builder.add_conditional_edges(
    "owner_approval",
    after_approval,
    {
        "operations": "operations",
        "decline": "decline",
    }
)

builder.add_edge("operations", END)
builder.add_edge("decline", END)


# 11. Compile graph
graph = builder.compile(
    checkpointer=InMemorySaver()
)
