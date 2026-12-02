import csv
import os
from dotenv import load_dotenv, find_dotenv
from langchain_groq import ChatGroq

load_dotenv(find_dotenv(), override=True)

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2,
    max_retries=3,
)

# Smart Mobile Store catalogue
MOBILE_CATALOGUE = {
    "iPhone 15": 55000,
    "Samsung Galaxy S24": 45000,
    "OnePlus 12": 60000,
    "Redmi Note 13": 18000,
}

STORAGE_OPTIONS = ["128GB", "256GB", "512GB"]

# Temporary business-rule defaults.
# Replace these with your actual rules when you decide them.
DISCOUNT_RATE = 0.0
HOME_DELIVERY_FEE = 0.0

ORDER_FIELDS = [
    "customer_name",
    "mobile_model",
    "qty",
    "storage",
    "delivery_type",
    "delivery_date",
    "unit_price",
    "discount",
    "delivery_fee",
    "total",
    "notes",
]


def calculate_order_totals(
    mobile_model: str,
    qty: int,
    delivery_type: str,
) -> dict:
    """Calculate the order total using the configured store rules."""

    if mobile_model not in MOBILE_CATALOGUE:
        raise ValueError(f"Model not found in catalogue: {mobile_model}")

    if qty < 1:
        raise ValueError("Quantity must be at least 1.")

    if delivery_type not in ("home_delivery", "store_pickup"):
        raise ValueError("Delivery type must be home_delivery or store_pickup.")

    unit_price = MOBILE_CATALOGUE[mobile_model]
    subtotal = unit_price * qty
    discount = round(subtotal * DISCOUNT_RATE, 2)

    delivery_fee = (
        HOME_DELIVERY_FEE if delivery_type == "home_delivery" else 0
    )

    total = subtotal - discount + delivery_fee

    return {
        "unit_price": unit_price,
        "discount": discount,
        "delivery_fee": delivery_fee,
        "total": total,
    }


def save_order(order: dict, path: str = "data/orders.csv") -> None:
    """Append one owner-approved order to the CSV file."""

    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)

    file_exists = os.path.exists(path)
    file_is_empty = file_exists and os.path.getsize(path) == 0

    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=ORDER_FIELDS)

        if not file_exists or file_is_empty:
            writer.writeheader()

        writer.writerow({
            field: order.get(field, "")
            for field in ORDER_FIELDS
        })
