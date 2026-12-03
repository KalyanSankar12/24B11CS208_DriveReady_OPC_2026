import csv
import os
from dotenv import load_dotenv, find_dotenv
from langchain.tools import tool
from langchain_groq import ChatGroq

load_dotenv(find_dotenv(), override=True)

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2,
    max_retries=3,
)

MOBILE_CATALOGUE = {
    "iphone 15": 55000,
    "samsung galaxy s24": 45000,
    "oneplus 12": 60000,
    "redmi note 13": 18000,
}

STORAGE_OPTIONS = ["128GB", "256GB", "512GB"]

STORE_HOURS = {
    "monday": "9:00 AM to 8:00 PM",
    "tuesday": "9:00 AM to 8:00 PM",
    "wednesday": "9:00 AM to 8:00 PM",
    "thursday": "9:00 AM to 8:00 PM",
    "friday": "9:00 AM to 8:00 PM",
    "saturday": "9:00 AM to 8:00 PM",
    "sunday": "10:00 AM to 6:00 PM",
}

SMART_MOBILE_FAQS = {
    "catalogue": (
        "Available models are iPhone 15, Samsung Galaxy S24, "
        "OnePlus 12, and Redmi Note 13."
    ),
    "prices": (
        "iPhone 15 costs Rs 55,000; Samsung Galaxy S24 costs Rs 45,000; "
        "OnePlus 12 costs Rs 60,000; Redmi Note 13 costs Rs 18,000."
    ),
    "storage": "Available storage options are 128GB, 256GB, and 512GB.",
    "notice": "Orders require at least 24 hours' advance notice.",
    "hours": (
        "The store is open Monday to Saturday from 9:00 AM to 8:00 PM, "
        "and Sunday from 10:00 AM to 6:00 PM."
    ),
}

ORDER_FIELDS = [
    "customer_name",
    "mobile_model",
    "storage",
    "qty",
    "delivery_type",
    "requested_date",
    "unit_price",
    "total",
    "notes",
]


def resolve_mobile_model(model: str) -> str | None:
    """Match a customer phrase to a listed mobile model."""
    cleaned = model.lower().strip()
    if cleaned in MOBILE_CATALOGUE:
        return cleaned

    for catalogue_model in MOBILE_CATALOGUE:
        if catalogue_model in cleaned or cleaned in catalogue_model:
            return catalogue_model

    return None


@tool
def get_price(mobile_model: str, qty: int = 1) -> str:
    """Look up a Smart Mobile Store phone price and calculate the item total."""
    matched = resolve_mobile_model(mobile_model)
    if matched is None:
        return (
            f"'{mobile_model}' is not in the current catalogue. "
            "I will check with the store owner."
        )

    if qty < 1:
        return "Quantity must be at least 1."

    unit_price = MOBILE_CATALOGUE[matched]
    return f"{qty} x {matched} at Rs {unit_price:,} each = Rs {unit_price * qty:,}."


@tool
def is_open(day: str) -> str:
    """Check Smart Mobile Store opening hours for a day of the week."""
    hours = STORE_HOURS.get(day.lower().strip())
    if hours is None:
        return "Please specify a weekday, Monday through Sunday."
    return f"The store is open on {day.strip().capitalize()} from {hours}."


@tool
def search_faq(question: str) -> str:
    """Answer questions using confirmed Smart Mobile Store facts and policies."""
    q = question.lower()

    if any(word in q for word in ["price", "cost", "how much", "rate"]):
        return SMART_MOBILE_FAQS["prices"]
    if any(word in q for word in ["storage", "gb", "memory"]):
        return SMART_MOBILE_FAQS["storage"]
    if any(word in q for word in ["notice", "advance", "how early", "order"]):
        return SMART_MOBILE_FAQS["notice"]
    if any(word in q for word in ["hour", "open", "close", "time"]):
        return SMART_MOBILE_FAQS["hours"]
    if any(word in q for word in ["model", "available", "catalogue", "phone"]):
        return SMART_MOBILE_FAQS["catalogue"]

    return "I don't have confirmed information about that. I will check with the store owner."


def calculate_order_totals(mobile_model: str, qty: int) -> dict:
    """Calculate the total using the store's listed phone price."""
    matched = resolve_mobile_model(mobile_model)
    if matched is None:
        raise ValueError(f"'{mobile_model}' is not in the Smart Mobile Store catalogue.")
    if qty < 1:
        raise ValueError("Quantity must be at least 1.")

    unit_price = MOBILE_CATALOGUE[matched]
    return {
        "unit_price": unit_price,
        "total": unit_price * qty,
    }


def save_order(order: dict, path: str = "data/orders.csv") -> None:
    """Append an owner-approved order to the CSV file."""
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)

    is_new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=ORDER_FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow({field: order.get(field, "") for field in ORDER_FIELDS})
