import asyncio
import json
import os
import sys

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from ska.auth.keys import AuthenticationError, resolve_api_key
from ska.mcp.tools import McpToolHandler

app = Server("secure-knowledge-assistant")


def _get_handler() -> McpToolHandler:
    api_key = os.environ.get("SKA_API_KEY", "")
    return McpToolHandler(api_key)


@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="search_knowledge",
            description="Search company knowledge base (team access enforced by API key).",
            inputSchema={
                "type": "object",
                "properties": {"query": {"type": "string", "description": "Search query"}},
                "required": ["query"],
            },
        ),
        Tool(
            name="get_document_section",
            description="Fetch a document section by doc_id and section_id.",
            inputSchema={
                "type": "object",
                "properties": {
                    "doc_id": {"type": "string"},
                    "section_id": {"type": "string"},
                },
                "required": ["doc_id", "section_id"],
            },
        ),
        Tool(
            name="list_sources",
            description="List document titles visible to the caller's team.",
            inputSchema={"type": "object", "properties": {}},
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    try:
        resolve_api_key(os.environ.get("SKA_API_KEY"))
    except AuthenticationError as e:
        return [TextContent(type="text", text=json.dumps({"error": "unauthorized", "message": str(e)}))]

    handler = _get_handler()
    try:
        if name == "search_knowledge":
            result = handler.search_knowledge(arguments.get("query", ""))
        elif name == "get_document_section":
            result = handler.get_document_section(
                arguments.get("doc_id", ""), arguments.get("section_id", "")
            )
        elif name == "list_sources":
            result = handler.list_sources()
        else:
            result = {"error": "unknown_tool"}
    except AuthenticationError as e:
        result = {"error": "unauthorized", "message": str(e)}

    return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False))]


async def _main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


def run_stdio() -> None:
    if not os.environ.get("SKA_API_KEY"):
        print("SKA_API_KEY environment variable is required for MCP server.", file=sys.stderr)
        sys.exit(1)
    asyncio.run(_main())


if __name__ == "__main__":
    run_stdio()