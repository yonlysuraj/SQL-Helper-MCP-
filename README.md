# MCP SQL Helper (Python + Groq)

This project is a Model Context Protocol (MCP) server that exposes SQL tools using a free Groq API key.

## Features

- `text_to_sql`: Convert plain English request + schema to SQL
- `explain_sql`: Explain SQL query behavior in simple terms
- `fix_sql_error`: Fix broken SQL using DB error messages

## 1) Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 2) Configure environment

Copy `.env.example` to `.env` and add your real key:

```bash
copy .env.example .env
```

Edit `.env`:

```env
GROQ_API_KEY=your_real_key
GROQ_MODEL=llama-3.1-8b-instant
```

Get free key from Groq console.

## 3) Run the MCP server (correct way)

This server uses MCP stdio transport. Start it from an MCP host/client (not as a standalone terminal app).

Use your MCP client configuration to run this command:

```bash
.venv\Scripts\python.exe server.py
```

If you use a global Python install:

```bash
python server.py
```

When started by an MCP client, stdin/stdout are used for JSON-RPC and tools become discoverable.

## 4) Quick local check

You can still test startup behavior in terminal:

```bash
python server.py
```

If launched directly in terminal, the server now exits with a clear message telling you to launch it from an MCP client.

## 5) Why the earlier JSON error happened

Error like "Invalid JSON: EOF while parsing a value" appears when stdio MCP server receives no JSON-RPC input. That happens if run directly in shell without an MCP client.

## 6) Example tool inputs

### text_to_sql

- `question`:
  `top 5 customers by total order amount in 2025`
- `schema`:
  ```
  customers(id, name)
  orders(id, customer_id, order_date, total_amount)
  ```
- `dialect`: `postgresql`

### explain_sql

- `query`:
  `SELECT customer_id, SUM(total_amount) FROM orders GROUP BY customer_id;`

### fix_sql_error

- `query`:
  `SELECT namee FROM customers;`
- `error_message`:
  `column "namee" does not exist`
- `schema`:
  `customers(id, name)`

## Notes

- Keep schemas concise and accurate for better SQL output.
- For production use, add query safety policies and allow-listing.
