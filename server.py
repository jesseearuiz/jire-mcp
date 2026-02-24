import os
import json
import asyncio
import httpx
from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

load_dotenv()

JIRA_URL   = os.environ.get("JIRA_URL", "").rstrip("/")
JIRA_EMAIL = os.environ.get("JIRA_EMAIL", "")
JIRA_TOKEN = os.environ.get("JIRA_TOKEN", "")

app = Server("jira-mcp")


async def jira_get(path, params={}):
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(
            f"{JIRA_URL}/rest/api/3{path}",
            auth=(JIRA_EMAIL, JIRA_TOKEN),
            headers={"Accept": "application/json"},
            params=params,
        )
        r.raise_for_status()
        return r.json()


def get_text(node):
    if not node: return ""
    if isinstance(node, str): return node
    if node.get("type") == "text": return node.get("text", "")
    return " ".join(get_text(c) for c in node.get("content", [])).strip()


@app.list_tools()
async def list_tools():
    return [
        types.Tool(
            name="get_issues",
            description="Get a list of Jira issues from project DP. Optionally filter by a search term.",
            inputSchema={
                "type": "object",
                "properties": {
                    "search": {
                        "type": "string",
                        "description": "Optional text to search for in issue names/descriptions.",
                    }
                },
            },
        )
    ]


@app.call_tool()
async def call_tool(name, arguments):
    try:
        search = arguments.get("search", "")
        jql = f'project = DP AND text ~ "{search}" ORDER BY updated DESC' if search \
              else "project = DP ORDER BY updated DESC"
        data = await jira_get("/search/jql", {"jql": jql, "maxResults": 25, "fields": "summary,description"})
        issues = [
            {
                "key": i["key"],
                "name": i["fields"].get("summary", ""),
                "description": get_text(i["fields"].get("description")),
            }
            for i in data.get("issues", [])
        ]
        result = issues
    except Exception as e:
        result = {"error": str(e)}

    return [types.TextContent(type="text", text=json.dumps(result, indent=2))]


async def main():
    async with stdio_server() as (read, write):
        await app.run(read, write, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())