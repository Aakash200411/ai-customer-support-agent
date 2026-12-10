# AI Customer Support Resolution Agent

An Agentic AI-powered customer support backend that understands customer issues, retrieves order information, checks historical delivery data, searches support policies, and manages support tickets through a multi-step tool-calling workflow.

Built using **Python, LangChain, LangGraph, Groq, Pandas, Pydantic, and SQLite**.

## Project Overview

Traditional customer support systems often rely on predefined responses and manual information retrieval.

This project explores how an AI agent can handle customer support requests by reasoning about the request, selecting appropriate tools, retrieving relevant information, and generating a contextual response.

The agent uses historical Brazilian e-commerce data from the Olist dataset and a set of demonstration support policies.

It can:
- Understand customer questions about orders and delivery.
- Retrieve order, customer, item, payment, and review information.
- Assess historical delivery performance.
- Retrieve relevant support policies.
- Analyze existing support tickets.
- Create and manage local support tickets when explicitly requested.
- Maintain conversation context using LangGraph checkpoint memory.

## Key Features

### 1. Agentic AI Workflow
- Uses LangGraph to orchestrate the agent workflow.
- Uses a Groq-hosted language model.
- Supports dynamic tool selection through LLM tool calling.
- Executes tools and incorporates their results into subsequent responses.
- Maintains conversation state using `MemorySaver`.

### 2. E-commerce Order Intelligence
- Loads historical Olist e-commerce data using Pandas.
- Retrieves order and customer information.
- Combines order items with product categories.
- Retrieves payment and review information.
- Determines historical delivery performance using available dates.

### 3. Support Policy Retrieval
- Searches a local JSON collection of demonstration support policies.
- Uses keyword and topic-based matching.
- Returns relevant policies for the identified customer issue.

### 4. Resolution Analysis
- Classifies customer issues into categories.
- Detects potential mismatches between ticket categories and customer messages.
- Handles negated requests and mixed customer intentions.
- Generates structured resolution decisions using Pydantic schemas.
- Supports confidence levels and human-review recommendations.

### 5. SQLite Ticket Management
- Creates and stores support tickets locally.
- Retrieves tickets by ticket ID.
- Lists tickets associated with an order.
- Updates ticket statuses when explicitly requested.
- Stores customer and agent ticket messages.
- Supports ticket history and read-only ticket analysis.

### 6. Testing and Reliability
- Automated tests using Pytest.
- Unit tests for resolution logic, tools, ticket storage, and validation.
- Agent workflow tests.
- Live Groq integration tests.
- SQLite transaction handling and foreign-key enforcement.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development |
| LangChain | LLM integration and tool definitions |
| LangGraph | Agent orchestration and conversation state |
| Groq | Language model inference |
| Pandas | E-commerce dataset processing |
| Pydantic | Structured schemas and validation |
| SQLite | Local ticket and message persistence |
| Pytest | Automated testing |


## Architecture

```mermaid
flowchart TD
    A[Customer Request] --> B[LangGraph Assistant Node]
    B <--> C[Groq LLM]
    B --> D{Tool Calls Requested?}

    D -->|Yes| E[LangGraph Tool Node]
    E --> F[Agent Tools]

    F --> G[Olist Historical Data]
    F --> H[Demo Support Policies]
    F --> I[Resolution Engine]
    F --> J[SQLite Ticket Database]

    G --> E
    H --> E
    I --> E
    J --> E

    E --> B

    D -->|No| K[Final Response Validation]
    K --> L[Customer Response]

    M[MemorySaver Checkpointer] -.-> B
```

The assistant uses Groq to understand the request and decide whether tools are needed. LangGraph executes the selected tools, retrieves the relevant data, and returns the results to the assistant for further processing.

When the assistant produces a final response, response validation checks for unsupported promises before the response is returned.

Conversation state is maintained through LangGraph's `MemorySaver` checkpointing.
```

## Project Structure

```text
ai-customer-support-agent/
│
├── data/
│   ├── policies/
│   │   └── demo_support_policies.json
│   ├── raw/
│   │   └── olist/
│   │       └── Required Olist CSV files
│   └── support_tickets.db
│
├── scripts/
│   ├── test_agent.py
│   ├── inspect_agent_flow.py
│   ├── inspect_data.py
│   ├── analyze_olist_relationships.py
│   ├── test_agent_tools.py
│   ├── test_customer_history.py
│   ├── test_delivery_status.py
│   ├── test_order_lookup.py
│   └── test_policy_search.py
│
├── src/
│   ├── agent.py
│   ├── agent_tools.py
│   ├── data/
│   │   ├── olist_data.py
│   │   ├── policy_data.py
│   │   └── ticket_data.py
│   └── resolution/
│       ├── engine.py
│       ├── schemas.py
│       └── service.py
│
├── tests/
│   └── Automated test files
│
├── .env
├── .gitignore
└── requirements.txt
```

The SQLite database is initialized automatically when the ticket database connection is opened.

## Installation and Setup

### Prerequisites

- Python 3.12 recommended.
- A Groq API key.
- The required Olist dataset files.

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd ai-customer-support-agent
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
GOOGLE_API_KEY=your_google_api_key
GEMINI_MODEL=your_gemini_model_name
```

The Groq key is required for the main agent.

The Google/Gemini variables are optional and are only used by the separate Gemini connection test.

Never commit your `.env` file or expose API keys.

### 5. Download and configure the Olist dataset

The project uses the Brazilian E-Commerce Public Dataset by Olist.

Place the following seven CSV files inside:

```text
data/raw/olist/
```

Required files:

```text
olist_orders_dataset.csv
olist_customers_dataset.csv
olist_order_items_dataset.csv
olist_order_payments_dataset.csv
olist_order_reviews_dataset.csv
olist_products_dataset.csv
product_category_name_translation.csv
```

The application checks for the required files during data initialization.

The Olist dataset contains historical e-commerce records. It is not a live order-tracking service.

### 6. Run the agent

From the project root:

```powershell
python -m scripts.test_agent
```

The CLI allows you to interact with the customer support agent.

## Testing

### Run the automated test suite

Run the tests that do not require live Groq API calls:

```powershell
python -m pytest tests/ -v --ignore=tests/test_groq_integration.py --ignore=tests/test_groq_ticket.py
```

### Run Groq integration tests

The live integration tests require a valid `GROQ_API_KEY`.

```powershell
python -m pytest tests/test_groq_integration.py -v
```

Ticket integration tests:

```powershell
python -m pytest tests/test_groq_ticket.py -v
```

Run live tests individually if API rate limits are encountered.

### Check dependency compatibility

```powershell
python -m pip check
```

## Data and Storage

### Olist dataset

The Olist dataset provides historical information about:
- Orders
- Customers
- Order items
- Payments
- Product categories
- Reviews

### Support policies

The project includes demonstration support policies stored in:

```text
data/policies/demo_support_policies.json
```

These policies are illustrative and should not be treated as verified policies of an actual company.

### SQLite database

Support tickets and ticket messages are persisted locally in:

```text
data/support_tickets.db
```

The database contains:
- `support_tickets`
- `ticket_messages`

Database operations use parameterized SQL queries, transaction handling, and foreign-key constraints.

## Current Limitations

- Order and delivery information comes from historical Olist records, not live carrier tracking.
- Support policies are demonstration policies.
- Tickets and messages are stored locally in SQLite.
- Ticket creation and updates do not contact an external support team.
- The project does not currently include a frontend or deployed API.
- Policy retrieval currently uses keyword and topic matching rather than semantic vector search.

## Future Improvements

Potential extensions include:
- A REST API layer for external application integration.
- Persistent conversation storage.
- More advanced policy retrieval.
- Integration with live order and shipping APIs.
- Additional customer support workflows.
- A web-based customer support interface.

## Project Goal

The goal of this project is to demonstrate practical backend engineering and Agentic AI development through tool orchestration, structured data retrieval, resolution logic, persistent ticket management, conversation state, and automated testing.

---

**Note:** This is a portfolio and learning project. It does not represent a production customer support platform.