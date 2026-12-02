# 🚀 Day 7 – Smart Mobile Store Order Approval System

## 📌 Overview

In Day 7, we extend the **Smart Mobile Store AI assistant** into an order approval workflow using **LangChain, LangGraph, Groq, and CSV storage**.

The system extracts order details from a customer's message, calculates the order total, and pauses for the store owner to approve or reject the order.

- 🧾 **Sales node** – extracts customer and order details.
- 🧮 **Order calculation** – calculates unit price, discount, delivery fee, and total.
- 🙋 **Owner approval** – asks the owner to approve or reject the order.
- 💾 **Operations node** – saves an approved order to a CSV file.
- ❌ **Decline node** – responds when the owner rejects the order.

The main goal is to ensure that an order is **not saved until the owner approves it**.

---

## 🎯 Learning Objectives

By completing Day 7, you will understand how to:

- Build a multi-step workflow with LangGraph.
- Extract structured order information using Pydantic.
- Validate mobile models, quantity, storage, and delivery type.
- Calculate order totals using Python functions.
- Pause a graph using `interrupt()`.
- Resume a paused graph using `Command(resume=...)`.
- Maintain graph execution using a checkpointer and thread ID.
- Save approved orders in a CSV file.
- Test approval, rejection, and invalid-item scenarios.
- Run the order assistant through a terminal interface.

---

## 🧰 Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| LangChain | Language-model integration |
| Groq | Provides the LLM |
| LangGraph | Controls the order workflow |
| Pydantic | Defines and validates order data |
| `python-dotenv` | Loads environment variables from `.env` |
| CSV | Stores approved orders |
| `InMemorySaver` | Keeps graph checkpoint state in memory |
| `uuid` | Creates a unique thread ID for each request |

---

## 📁 Project Structure

The supplied code uses separate Python modules and a CSV data file.

```text
Day-7/
│
├── graph.py          # Order state, nodes, routing, and graph
├── tools.py          # Groq model, pricing, calculations, and CSV saving
├── main.py           # Interactive customer and owner approval flow
├── test.py           # Automated workflow tests
├── .env              # GROQ_API_KEY (keep private)
├── requirements.txt  # Required Python packages
│
└── data/
    └── orders.csv    # Approved orders are stored here
```

*The filenames above match the imports and paths shown in the supplied code. Your actual folder may use different filenames.*

---

## ⚙️ Step 1 – Install Dependencies

The `requirements.txt` file contains:

```text
langchain
langchain-groq
langgraph
pydantic
python-dotenv
```

Install all dependencies from the project folder:

```bash
pip install -r requirements.txt
```

You can also install them individually:

```bash
pip install langchain langchain-groq langgraph pydantic python-dotenv
```

---

## 🔐 Step 2 – Configure the Groq API Key

The model configuration loads the key from an environment file:

```python
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv(), override=True)
```

Create a file named `.env` in the project folder:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Then initialize the model:

```python
from langchain_groq import ChatGroq

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2,
    max_retries=3,
)
```

**Parameter meanings:**

- `model` – selects the Groq model.
- `temperature=0.2` – keeps responses relatively consistent.
- `max_retries=3` – allows retries for certain failed requests.

🔒 **Security:** Never upload `.env` to GitHub. Add `.env` to `.gitignore`. If an actual API key has been pasted into a notebook, chat, screenshot, or public repository, revoke/rotate it in the Groq console and replace it with a new secret. Do not reuse an exposed key.

---

## 📱 Step 3 – Define the Mobile Store Catalogue

The store catalogue is defined in `tools.py`:

```python
MOBILE_CATALOGUE = {
    "iPhone 15": 55000,
    "Samsung Galaxy S24": 45000,
    "OnePlus 12": 60000,
    "Redmi Note 13": 18000,
}

STORAGE_OPTIONS = ["128GB", "256GB", "512GB"]
```

The dictionary stores each supported mobile model and its unit price.

| Mobile model | Unit price |
|---|---:|
| iPhone 15 | ₹55,000 |
| Samsung Galaxy S24 | ₹45,000 |
| OnePlus 12 | ₹60,000 |
| Redmi Note 13 | ₹18,000 |

The accepted storage options are `128GB`, `256GB`, and `512GB`.

📌 In the supplied calculation code, the price is based on the mobile model. Storage is collected as an order detail but does not change the price.

---

## 🧮 Step 4 – Configure Discount and Delivery Rules

The supplied code defines:

```python
DISCOUNT_RATE = 0.0
HOME_DELIVERY_FEE = 0.0
```

These are temporary business-rule defaults:

- `DISCOUNT_RATE` – percentage rate used to calculate the discount.
- `HOME_DELIVERY_FEE` – fee added for home delivery.
- Store pickup has no delivery fee in the supplied calculation.

Both values are currently `0.0`, so the sample calculations apply no discount and no home-delivery charge.

### Calculate the order total

The `calculate_order_totals()` function:

1. Checks whether the mobile model exists in the catalogue.
2. Checks that quantity is at least 1.
3. Checks that delivery type is either `home_delivery` or `store_pickup`.
4. Calculates the subtotal.
5. Calculates the discount.
6. Adds the delivery fee, if applicable.
7. Returns the pricing details.

Formula:

```text
Subtotal = Unit Price × Quantity
Discount = Subtotal × Discount Rate
Total = Subtotal − Discount + Delivery Fee
```

The function returns `unit_price`, `discount`, `delivery_fee`, and `total`.

---

## 🧾 Step 5 – Define the Order Data Model

The `MobileOrder` Pydantic model in `graph.py` describes the information required for an order.

| Field | Meaning |
|---|---|
| `customer_name` | Customer's name |
| `mobile_model` | Selected phone from the store catalogue |
| `qty` | Number of phones; minimum is 1 |
| `storage` | 128GB, 256GB, or 512GB |
| `delivery_type` | `home_delivery` or `store_pickup` |
| `delivery_date` | Requested date supplied by the customer |
| `notes` | Optional customer notes |

`Literal` restricts fields such as mobile model, storage, and delivery type to the allowed values. `Field` adds descriptions and validation rules.

The model is connected to the Groq language model using:

```python
extractor = llm.with_structured_output(MobileOrder)
```

This allows the sales node to extract order details in a structured format rather than relying on free-form text.

---

## 🧠 Step 6 – Define the LangGraph State

The graph uses a `SmartMobileStoreState` structure:

```python
class SmartMobileStoreState(TypedDict, total=False):
    message: str
    order: dict
    approved: bool
    reply: str
```

The state carries information between graph nodes:

- `message` – customer's original message.
- `order` – extracted order and calculated totals.
- `approved` – owner's approval decision.
- `reply` – final response returned by the workflow.

`total=False` means that all fields are not required to be present at every stage.

---

## 🛍️ Step 7 – Understand the Sales Node

The `sales()` node is the first processing step.

### 1. Handle greetings

If the message is a simple greeting such as `hi`, `hello`, or `good morning`, it returns a welcome message and asks which mobile the customer wants.

### 2. Extract and calculate an order

For other messages, it:

1. Sends the customer's message to the structured-output extractor.
2. Receives the `MobileOrder` fields.
3. Calls `calculate_order_totals()`.
4. Combines the extracted order details and calculated totals.
5. Places the resulting order dictionary into the graph state.

The sales node prepares the order. It does **not** save it to the CSV file.

---

## 🙋 Step 8 – Add Owner Approval with `interrupt()`

The `owner_approval()` node pauses the workflow:

```python
decision = interrupt({
    "question": "Approve this Smart Mobile Store order?",
    "order": state["order"],
})
```

The interruption sends the order details to the application so the store owner can review them.

The owner's response is interpreted as follows:

- `yes` or `y` → approved.
- Any other response → not approved.

The result is stored in the `approved` state field.

**Why is this important?**

The owner gets a chance to check the customer name, mobile model, quantity, storage, delivery choice, requested date, and total before the order is saved.

---

## 💾 Step 9 – Save Approved Orders

The `operations()` node runs only when the owner approves the order.

It calls:

```python
save_order(order)
```

The `save_order()` function in `tools.py`:

1. Creates the `data` folder if it does not exist.
2. Opens `data/orders.csv` in append mode.
3. Writes the CSV header if the file is new or empty.
4. Writes the order fields as a new row.

The CSV columns are:

```text
customer_name
mobile_model
qty
storage
delivery_type
delivery_date
unit_price
discount
delivery_fee
total
notes
```

This means approved orders are stored in a file that can be opened with Excel or another spreadsheet application.

---

## ❌ Step 10 – Handle Rejected Orders

If the owner does not approve the order, the graph routes to the `decline()` node.

The node returns a message explaining that the order cannot be confirmed right now and that the store owner will follow up.

The rejected order is **not** passed to `save_order()` by this workflow.

---

## 🔀 Step 11 – Build the LangGraph Workflow

The graph contains four nodes:

| Node | Responsibility |
|---|---|
| `sales` | Handles greetings or extracts and calculates an order |
| `owner_approval` | Pauses and asks the owner for a decision |
| `operations` | Saves an approved order and creates a confirmation reply |
| `decline` | Returns a rejection reply |

### Workflow diagram

```text
                 Customer Message
                        |
                        v
                   SALES NODE
                        |
              Is there an order?
                 /           \\
               No             Yes
               |               |
               v               v
              END        OWNER APPROVAL
                               |
                        Owner's decision
                          /         \\
                       YES           NO
                        |             |
                        v             v
                  OPERATIONS       DECLINE
                        |             |
                  Save to CSV         |
                        |             |
                        v             v
                       END           END
```

The graph uses conditional routing:

- `after_sales()` sends greetings directly to the end and orders to owner approval.
- `after_approval()` sends approved orders to operations and rejected orders to decline.

The graph is compiled with an in-memory checkpointer:

```python
from langgraph.checkpoint.memory import InMemorySaver

graph = builder.compile(
    checkpointer=InMemorySaver()
)
```

The checkpointer is important because the graph must retain its paused state while waiting for the owner's decision.

---

## ⏯️ Step 12 – Resume the Graph with `Command`

When a graph is interrupted, the application resumes it using:

```python
from langgraph.types import Command

result = graph.invoke(
    Command(resume=answer),
    config
)
```

The same `config` must be used when resuming the interrupted execution. It contains the thread ID that identifies the graph run.

The supplied code creates a unique thread ID using:

```python
import uuid

config = {
    "configurable": {
        "thread_id": str(uuid.uuid4())
    }
}
```

This lets LangGraph associate the owner's response with the correct paused workflow.

---

## 💻 Step 13 – Run the Interactive Application

The terminal application in `main.py`:

1. Displays the Smart Mobile Store heading.
2. Waits for the customer to enter a message.
3. Handles blank messages.
4. Exits when the user types `quit`, `exit`, or `q`.
5. Invokes the graph with a new thread ID.
6. Checks whether the graph has paused for approval.
7. Displays the extracted order to the owner.
8. Reads the owner's `yes` or `no` decision.
9. Resumes the graph.
10. Prints the final bot response.

Run the application from the project folder:

```bash
python main.py
```

Example interaction:

```text
Smart Mobile Store - Order Approval System
Type 'quit' to exit.

Customer: I'm Rahul. I want 1 iPhone 15, 128GB,
          for home delivery on 10 December 2026.

OWNER - Approve this order?
Customer: Rahul
Model: iPhone 15
Quantity: 1
Storage: 128GB
Delivery: home_delivery
Requested date: 10 December 2026
Total: ₹55000

Owner (yes/no): yes

Bot: Order confirmed, Rahul! ...
```

*The exact response wording depends on the order data and application execution.*

---

## 🧪 Step 14 – Test the Workflow

The supplied test script checks three important scenarios.

Run it with:

```bash
python test.py
```

### Test 1 – Owner approves the order

- Sends an iPhone 15 order request.
- Supplies `yes` as the owner decision.
- Checks that the response begins with `Order confirmed`.
- Checks that exactly one new CSV row is added.

**Expected:** The order is saved and the test passes.

### Test 2 – Owner rejects the order

- Sends a Samsung Galaxy S24 order request.
- Supplies `no` as the owner decision.
- Checks that the reply contains `can't confirm`.
- Checks that the CSV row count does not change.

**Expected:** No order is saved and the test passes.

### Test 3 – Invalid mobile item

- Sends a request for a scientific calculator, which is not in the mobile catalogue.
- Checks that the invalid request does not reach owner approval.
- Checks that no CSV row is added.

**Expected:** The structured extraction rejects the invalid item and no order is saved. The exact behavior depends on the model's structured-output implementation.

At the end, the test script prints the number of passed and failed tests.

---

## 📊 Step 15 – Understand the Order CSV

The sample CSV rows supplied with this task show orders with fields such as:

| Column | Example |
|---|---|
| `customer_name` | Rahul |
| `mobile_model` | iPhone 15 |
| `qty` | 1 |
| `storage` | 128GB |
| `delivery_type` | home_delivery |
| `delivery_date` | 10 December 2026 |
| `unit_price` | 55000 |
| `discount` | 0.0 |
| `delivery_fee` | 0.0 |
| `total` | 55000.0 |
| `notes` | Empty when no notes are supplied |

The CSV is the persistent order record used by the application. Unlike the in-memory graph checkpoint, the CSV rows remain in the file after the Python process ends.

---

## ▶️ How to Run the Complete Project

1. Open the Day-7 project folder in VS Code or a terminal.
2. Create and activate a Python virtual environment if you use one.
3. Install packages using `pip install -r requirements.txt`.
4. Add your Groq API key to `.env`.
5. Confirm that `.env` is listed in `.gitignore`.
6. Check that `tools.py` contains the model, catalogue, calculation, and CSV-saving functions.
7. Check that `graph.py` contains the state, nodes, routing, and compiled graph.
8. Run `python main.py` to try the interactive approval flow.
9. Enter a customer order and review the order details.
10. Approve or reject the order.
11. Open `data/orders.csv` to inspect saved orders.
12. Run `python test.py` to test approval, rejection, and invalid-item handling.

---

## ⚠️ Important Notes

- **API key safety:** The supplied material included a value that looks like a real Groq API key. It is intentionally not reproduced here. Revoke or rotate it immediately if it is genuine, and keep the replacement in `.env`, never in source code or GitHub.
- **Owner approval:** The graph saves an order only after the approval path reaches the `operations` node.
- **Checkpointer:** `InMemorySaver` stores checkpoint data in memory. It does not provide durable checkpoint storage across application restarts.
- **CSV persistence:** Approved orders are appended to `data/orders.csv`. The CSV file is separate from LangGraph's in-memory checkpoint.
- **Unique thread IDs:** The interactive program creates a new UUID thread for each customer message. This is suitable for independent requests; resuming an interrupted run must use the same thread configuration used to start it.
- **Delivery and discount defaults:** The supplied values for `DISCOUNT_RATE` and `HOME_DELIVERY_FEE` are both zero. Update them when the store's actual business rules are known.
- **Date validation:** `delivery_date` is a string in the supplied Pydantic model. The code does not show calendar/date parsing or checks for past dates.
- **Storage pricing:** Storage is captured but does not affect the price in the supplied calculation function.
- **Invalid item test:** The test expects structured extraction to reject an unsupported item. The exact behavior depends on the model's structured-output implementation; validate this with your chosen model.
- **File/module names:** The terminal and test scripts import `graph` and `tools`. Keep those modules importable from the project directory.

---

## 📚 Important Concepts to Remember

| Concept | Meaning |
|---|---|
| Pydantic `BaseModel` | Defines the expected order structure |
| `Literal` | Restricts a field to allowed values |
| Structured output | Extracts model responses into a defined schema |
| LangGraph state | Carries order data through the workflow |
| Graph node | Performs one task in the workflow |
| Conditional edge | Chooses the next node based on state |
| `interrupt()` | Pauses graph execution for human input |
| `Command(resume=...)` | Continues a paused graph with the owner's decision |
| Checkpointer | Stores graph state for pause and resume |
| Thread ID | Identifies a particular graph execution |
| CSV writer | Appends approved order records to a CSV file |

---

## ✅ Key Takeaways

By completing Day 7, you learned how to:

- Extract and validate mobile order details.
- Calculate price, discount, delivery fee, and total.
- Build a human-in-the-loop approval workflow.
- Pause and resume a LangGraph execution.
- Save only approved orders to a CSV file.
- Handle rejected and invalid orders.
- Build an interactive terminal-based order application.
- Test the main approval and rejection paths.

## 🏁 Final Summary

**Day 7 adds human approval and persistent order storage to the Smart Mobile Store assistant.** The sales node prepares an order, the owner reviews it, and the graph either saves the approved order to CSV or declines it. This makes the workflow safer and gives the store owner control over order confirmation.

🚀 **End of Day 7 – Human-in-the-Loop Order Approval with LangGraph**
