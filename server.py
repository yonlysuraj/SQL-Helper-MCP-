import os
import sys
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from groq import Groq
from mcp.server.fastmcp import FastMCP

PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

MODEL_NAME = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")


class GroqSQLHelper:
    def __init__(self) -> None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY is missing. Add it to your environment or .env file.")
        self.client = Groq(api_key=api_key)

    def _chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> str:
        response = self.client.chat.completions.create(
            model=MODEL_NAME,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = response.choices[0].message.content
        return (content or "").strip()

    @staticmethod
    def _extract_sql(text: str) -> str:
        if "```" not in text:
            return text.strip()

        parts = text.split("```")
        if len(parts) < 2:
            return text.strip()

        block = parts[1].strip()
        if block.lower().startswith("sql"):
            block = block[3:].strip()
        return block

    def text_to_sql(self, question: str, schema: str, dialect: str = "postgresql") -> str:
        system_prompt = (
            "You are an expert SQL assistant. "
            "Generate a correct SQL query for the given schema and request. "
            "Return only SQL in a single fenced sql block."
        )
        user_prompt = (
            f"SQL dialect: {dialect}\n\n"
            f"Database schema:\n{schema}\n\n"
            f"User request:\n{question}\n\n"
            "Important rules:\n"
            "1) Prefer explicit column names over SELECT *.\n"
            "2) Use safe, readable aliases.\n"
            "3) If the request is ambiguous, provide the most reasonable query."
        )
        raw = self._chat(system_prompt, user_prompt)
        return self._extract_sql(raw)

    def explain_sql(self, query: str, dialect: str = "postgresql") -> str:
        system_prompt = (
            "You explain SQL clearly for developers. "
            "Focus on joins, filters, grouping, ordering, and performance notes."
        )
        user_prompt = (
            f"SQL dialect: {dialect}\n\n"
            f"Query:\n{query}\n\n"
            "Explain:\n"
            "1) What it does\n"
            "2) Step-by-step logic\n"
            "3) Possible edge cases\n"
            "4) One practical optimization suggestion"
        )
        return self._chat(system_prompt, user_prompt, temperature=0.2)

    def fix_sql_error(
        self,
        query: str,
        error_message: str,
        schema: Optional[str] = None,
        dialect: str = "postgresql",
    ) -> str:
        system_prompt = (
            "You are an expert SQL debugger. "
            "Fix the query based on the error and return:\n"
            "1) Corrected SQL in one fenced sql block\n"
            "2) A short reason below the block."
        )
        schema_text = schema if schema else "(no schema provided)"
        user_prompt = (
            f"SQL dialect: {dialect}\n\n"
            f"Schema:\n{schema_text}\n\n"
            f"Broken query:\n{query}\n\n"
            f"Error:\n{error_message}"
        )
        return self._chat(system_prompt, user_prompt)


mcp = FastMCP("sql-helper")
helper = GroqSQLHelper()


@mcp.tool()
def text_to_sql(question: str, schema: str, dialect: str = "postgresql") -> str:
    """Convert natural language to SQL using schema context."""
    return helper.text_to_sql(question=question, schema=schema, dialect=dialect)


@mcp.tool()
def explain_sql(query: str, dialect: str = "postgresql") -> str:
    """Explain a SQL query in plain English with one optimization tip."""
    return helper.explain_sql(query=query, dialect=dialect)


@mcp.tool()
def fix_sql_error(
    query: str,
    error_message: str,
    schema: Optional[str] = None,
    dialect: str = "postgresql",
) -> str:
    """Fix a SQL query from an error message."""
    return helper.fix_sql_error(
        query=query,
        error_message=error_message,
        schema=schema,
        dialect=dialect,
    )


if __name__ == "__main__":
    # FastMCP stdio servers are launched by an MCP client that sends JSON-RPC on stdin.
    # If started directly in an interactive terminal, stdin is not a JSON-RPC stream.
    if sys.stdin.isatty():
        print(
            "This server uses MCP stdio transport and must be launched by an MCP client.",
            file=sys.stderr,
        )
        print(
            "Configure your MCP host/client to run: .venv\\Scripts\\python.exe server.py",
            file=sys.stderr,
        )
        raise SystemExit(1)

    mcp.run()
