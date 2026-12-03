# 🚀 Day 8 – Smart Mobile Store AI Workforce

## 📌 Project Overview

Day 8 builds a **multi-agent AI workforce for Smart Mobile Store** using LangChain and LangGraph. A supervisor routes each request to a specialist worker:

- **Sales & Support** answers customer questions, checks prices and store hours, and collects mobile orders.
- **Marketing** drafts promotional posts when the owner requests them.
- **Owner Approval** pauses a complete order until the owner responds with yes or no.
- **Operations** saves an approved order to CSV and prepares an invoice.
- **Decline Handler** responds when an order is rejected.

The application runs in the terminal and includes automated tests for the main workflows.

## 🎯 Learning Objectives

1. Create multiple specialised agents for different business tasks.
2. Use a supervisor to route requests to the correct worker.
3. Define shared workflow data using `TypedDict`.
4. Use Pydantic structured output to extract and validate orders.
5. Build a multi-step workflow with LangGraph `StateGraph`.
6. Pause execution using `interrupt()` for human approval.
7. Resume a paused workflow using `Command(resume=...)`.
8. Save approved orders in a CSV file and generate invoices.
9. Add logging, recursion protection, and automated tests.

## 🧰 Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| LangChain | Agent creation and model/tool integration |
| LangChain Groq | Connects to the Groq-hosted model |
| Groq `openai/gpt-oss-20b` | Language model used by agents and supervisor |
| LangGraph | Workflow orchestration and human approval |
| Pydantic | Structured order and supervisor decision validation |
| `typing_extensions` | `TypedDict` shared state definition |
| python-dotenv | Loads the API key from `.env` |
| CSV | Stores approved orders |
| UUID | Creates a unique workflow thread ID |
| Python logging | Records activity in `team.log` |

## 📁 Project Structure

```text
DAY8/
│
├── app.py              # Command-line application
├── agents.py           # Sales, marketing, approval, operations and decline workers
├── team.py             # Shared state, supervisor and LangGraph workflow
├── tools.py            # LLM, catalogue, tools, calculations and CSV saving
├── test_team.py        # Automated workflow tests
├── .env                # Groq API key (keep private)
├── team.log            # Runtime logs
│
└── data/
    └── orders.csv      # Approved mobile orders
```

`team.log` and `data/orders.csv` may be created or updated when the application runs. Never commit the real `.env` file to GitHub.

## 📱 Smart Mobile Store Catalogue

| Mobile model | Unit price |
|---|---:|
| iPhone 15 | ₹55,000 |
| Samsung Galaxy S24 | ₹45,000 |
| OnePlus 12 | ₹60,000 |
| Redmi Note 13 | ₹18,000 |

**Storage options:** `128GB`, `256GB`, and `512GB`.

The current calculation is:

```text
Total = Unit Price × Quantity
```

The code does not apply delivery charges, discounts, or storage-based price changes.

## 🧠 How the System Works

### 1. A customer or owner sends a message

The user enters a message in `app.py`. For example:

```text
What are your store opening hours?
```

```text
I'm Ravi. I want 1 iPhone 15, 128GB, for store pickup on 24 December.
```

```text
Owner: Write a short post introducing our available phones.
```

### 2. Supervisor selects the next worker

The `supervisor()` function in `team.py` first applies deterministic code rules. If no rule decides the route, it asks the LLM for a structured `Decision`. The supported routes are `sales`, `marketing`, `operations`, and `FINISH`. The supervisor logs its decision.

### 3. Sales & Support handles customer requests

The Sales Agent is created with `create_agent()` and has access to these tools:

| Tool | Purpose |
|---|---|
| `get_price()` | Looks up a listed phone model and calculates the price for a quantity |
| `is_open()` | Returns opening hours for a selected weekday |
| `search_faq()` | Answers supported questions about models, prices, storage, advance notice and store hours |

For an order, Sales collects the customer name, listed mobile model, storage, quantity, delivery type (`home_delivery` or `store_pickup`), and requested date.

The `checker` uses `llm.with_structured_output(OrderCheck)` to decide whether all required details are present. A complete order is converted into a dictionary and passed to `calculate_order_totals()`.

### 4. Marketing creates a draft

An owner message beginning with `Owner:` can be routed to the Marketing Agent. It creates a short Instagram or WhatsApp draft for review. The code does not automatically publish posts.

### 5. Owner approval pauses the workflow

A complete order reaches `owner_approval()`, which calls LangGraph's `interrupt()` function. The application displays the order details and asks the owner for `yes` or `no`.

- **Yes:** continue to Operations.
- **No:** move to the Decline Handler.

### 6. Operations saves the order and creates an invoice

After approval, `operations()` calls `save_order(order)`. The order is appended to `data/orders.csv`, and an invoice is created with the customer, model, storage, quantity, fulfilment type, requested date, unit price and total.

### 7. Decline Handler responds

If the owner rejects the order, `decline()` returns a polite response. The rejected order is not saved by Operations.

## 🔄 Workflow Diagram

```mermaid
flowchart TD
    A([START]) --> B[Supervisor]
    B -->|Customer question or order| C[Sales & Support]
    B -->|Owner marketing request| D[Marketing]
    B -->|Complete order ready| E{Owner Approval}
    B -->|FINISH| Z([END])
    C --> F[Supervisor checks updated state]
    D --> G[Draft post for owner review]
    G --> H[Supervisor]
    H --> Z
    F -->|Complete order| E
    F -->|Question answered| Z
    E -->|YES| I[Operations]
    E -->|NO| J[Decline Handler]
    I --> K[Save order to CSV]
    K --> L[Generate invoice]
    L --> M[Supervisor]
    J --> M
    M --> Z
```

## 🗂️ File-by-File Explanation

### `tools.py` – Business data and utility functions

- Loads environment variables with `load_dotenv()`.
- Creates the `ChatGroq` model using `openai/gpt-oss-20b`.
- Stores mobile catalogue prices, storage options, opening hours and FAQ facts.
- Defines `get_price`, `is_open`, and `search_faq` tools.
- Uses `resolve_mobile_model()` to match customer wording with a catalogue model.
- Uses `calculate_order_totals()` to calculate unit price and total.
- Uses `save_order()` to append approved orders to the CSV file.

### `agents.py` – Specialist workers

**Pydantic models:**

- `MobileOrder` describes a complete order and constrains the model, storage, delivery type and quantity.
- `OrderCheck` indicates whether all required order details are present.

**Worker functions:**

| Function | Responsibility |
|---|---|
| `sales()` | Answers questions and extracts complete orders |
| `marketing()` | Creates promotional post drafts |
| `owner_approval()` | Pauses for the owner's yes/no decision |
| `operations()` | Saves an approved order and creates an invoice |
| `decline()` | Handles rejected orders |

### `team.py` – Supervisor and workflow

- `TeamState` defines the shared information passed between nodes.
- `Decision` restricts the supervisor's routing choice.
- `SUPERVISOR_PROMPT` describes when each worker should be selected.
- `supervisor()` applies code rules first and uses structured LLM output when needed.
- `route()` returns the selected next step.
- `after_approval()` chooses Operations or Decline.
- `StateGraph` registers and connects all workflow nodes.
- `InMemorySaver()` provides in-memory checkpointing so an interrupted workflow can resume while the process is running.

### `app.py` – Command-line application

This is the project entry point. It configures logging, accepts messages, creates a unique `thread_id`, invokes the graph, displays an order when approval is needed, resumes the same workflow with `Command(resume=answer)`, and handles recursion or unexpected errors.

### `test_team.py` – Automated tests

| Test | Expected result |
|---|---|
| Customer question | Answer returned; no approval pause or new order row |
| Order approved | Approval pause; order saved; invoice generated |
| Order rejected | Approval pause; rejection response; CSV unchanged |
| Owner marketing request | Draft generated; no order saved |

The tests compare the CSV row count before and after each scenario.

### `data/orders.csv` – Order records

| Column | Meaning |
|---|---|
| `customer_name` | Customer's name |
| `mobile_model` | Selected catalogue model |
| `storage` | Requested storage |
| `qty` | Number of phones |
| `delivery_type` | Home delivery or store pickup |
| `requested_date` | Requested date as text |
| `unit_price` | Price of one phone |
| `total` | Unit price multiplied by quantity |
| `notes` | Optional order notes |

Only orders approved and passed to Operations are appended by `save_order()`.

## ⚙️ Setup and Installation

### Step 1 – Open the project folder

Open `DAY8` in VS Code or a terminal.

### Step 2 – Create a virtual environment (recommended)

**Windows PowerShell:**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt:

```cmd
venv\Scripts\activate
```

### Step 3 – Install dependencies

```bash
pip install langchain langchain-groq langgraph pydantic typing-extensions python-dotenv
```

### Step 4 – Configure the Groq API key

Create `.env` in the `DAY8` folder:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Replace the placeholder with your own key. Keep `.env` private and add it to `.gitignore`.

### Step 5 – Run the application

From inside `DAY8`:

```bash
python app.py
```

## 💬 Example Interactions

### Check store hours

**Input:**

```text
What are your store opening hours?
```

**Expected behaviour:** Sales uses the confirmed store-hours information and answers without owner approval.

### Check a phone price

**Input:**

```text
How much does the Samsung Galaxy S24 cost?
```

**Expected behaviour:** The agent checks the catalogue and returns ₹45,000.

### Place an order

**Input:**

```text
I'm Ravi. I want 1 iPhone 15, 128GB, for store pickup on 24 December.
```

**Expected workflow:** Sales extracts the order, calculates ₹55,000, and pauses for owner approval. Enter `yes` to save the order and generate the invoice.

### Reject an order

Submit a complete order and enter `no` at the approval prompt. The Decline Handler responds and the order is not added to the CSV file.

### Request a marketing post

**Input:**

```text
Owner: Write a short post introducing our available phones.
```

**Expected behaviour:** Marketing creates a draft for review; it does not publish the post.

To exit, enter `quit`, `exit`, or `q`.

## 🧪 Run the Automated Tests

From the `DAY8` folder:

```bash
python test_team.py
```

The test script checks customer questions, an approved order, a rejected order, and an owner marketing request. The approved-order test should add one CSV row; the other three should leave the row count unchanged.

> Tests call the configured language model, so a valid Groq API key and network access are required. Structured extraction and generated responses may vary by model response.

## 📝 Important Implementation Notes

- **Owner approval is required:** a complete order is not saved until the owner responds `yes` or `y`.
- **Rejected orders are not saved:** the Decline Handler does not call `save_order()`.
- **Checkpointing is in memory:** `InMemorySaver()` supports pause/resume during the running process; it is not durable across application restarts.
- **Order records are persistent:** approved orders are appended to `data/orders.csv`.
- **The same thread ID is required to resume:** `app.py` correctly reuses the original config after the interrupt.
- **Marketing is draft-only:** no social media publishing integration is implemented.
- **No stock, payment, discount or delivery-fee logic is implemented** in the supplied mobile-store code.
- **Requested date is stored as text:** the current model does not parse or validate calendar dates.
- **Storage does not affect price:** the calculation uses model price and quantity only.
- **The 24-hour advance-notice rule is prompt/FAQ guidance:** the order calculation does not enforce it programmatically.
- **Logging:** workflow and worker activity is written to `team.log` when logging is configured by the application or test runner.

## 🏁 Day 8 Key Takeaways

Day 8 moves from a single assistant to a coordinated **multi-agent AI workforce**. The supervisor routes tasks, specialist agents handle business responsibilities, and LangGraph manages the workflow. Human-in-the-loop approval adds a checkpoint before an order is saved. CSV storage keeps approved order records, while logging and automated tests help check application behaviour.

**Main concept:** Multiple specialised agents + supervisor routing + human approval + workflow orchestration = a structured AI-powered business application.

⭐ **Day 8 Completed – Smart Mobile Store AI Workforce**
