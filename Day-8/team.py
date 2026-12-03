import json
import logging
from typing import Literal

from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from tools import llm
from agents import sales, marketing, owner_approval, operations, decline

log = logging.getLogger("team")


class TeamState(TypedDict, total=False):
    message: str
    reply: str
    order: dict
    approved: bool
    invoice: str
    post: str
    done: list
    next: str


class Decision(BaseModel):
    next: Literal["marketing", "sales", "operations", "FINISH"]
    reason: str = Field(description="One short reason")


SUPERVISOR_PROMPT = """You manage the Smart Mobile Store team.
Choose who works next:
- marketing: the OWNER asks for a post or promotion text; owner messages start with "Owner:".
- sales: a customer asks a question or wants to place a mobile order.
- operations: a complete order exists and has not been processed.
- FINISH: the request has been handled.
Each worker acts at most once per request."""


decider = llm.with_structured_output(Decision)


def supervisor(state: TeamState) -> dict:
    """Apply simple code rules first, then use the LLM for routing."""
    done = state.get("done", [])

    if "approved" in state:
        next_step, reason = "FINISH", "order handled"
    elif "marketing" in done:
        next_step, reason = "FINISH", "post drafted"
    elif "sales" in done and not state.get("order"):
        next_step, reason = "FINISH", "customer question answered"
    elif state.get("order") and "operations" not in done:
        next_step, reason = "operations", "complete order ready"
    else:
        summary = {
            "message": state["message"],
            "done": done,
            "has_order": "order" in state,
        }
        decision = decider.invoke([
            ("system", SUPERVISOR_PROMPT),
            ("human", json.dumps(summary)),
        ])
        next_step, reason = decision.next, decision.reason

    log.info("supervisor -> %s (%s)", next_step, reason)
    return {"next": next_step}


def route(state: TeamState) -> str:
    return state["next"]


def after_approval(state: TeamState) -> str:
    return "operations" if state.get("approved") else "decline"


builder = StateGraph(TeamState)

for name, function in [
    ("supervisor", supervisor),
    ("sales", sales),
    ("marketing", marketing),
    ("owner_approval", owner_approval),
    ("operations", operations),
    ("decline", decline),
]:
    builder.add_node(name, function)

builder.add_edge(START, "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route,
    {
        "sales": "sales",
        "marketing": "marketing",
        "operations": "owner_approval",
        "FINISH": END,
    },
)

builder.add_conditional_edges(
    "owner_approval",
    after_approval,
    {"operations": "operations", "decline": "decline"},
)

for node in ["sales", "marketing", "operations", "decline"]:
    builder.add_edge(node, "supervisor")

graph = builder.compile(checkpointer=InMemorySaver())
