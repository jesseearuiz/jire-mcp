import os
import httpx
from dotenv import load_dotenv

load_dotenv()

JIRA_URL   = os.environ.get("JIRA_URL", "").rstrip("/")
JIRA_EMAIL = os.environ.get("JIRA_EMAIL", "")
JIRA_TOKEN = os.environ.get("JIRA_TOKEN", "")

def get_text(node):
    if not node: return ""
    if isinstance(node, str): return node
    if node.get("type") == "text": return node.get("text", "")
    return " ".join(get_text(c) for c in node.get("content", [])).strip()

resp = httpx.get(
    f"{JIRA_URL}/rest/api/3/search/jql",
    auth=(JIRA_EMAIL, JIRA_TOKEN),
    headers={"Accept": "application/json"},
    params={"jql": "project = DP ORDER BY updated DESC", "maxResults": 10, "fields": "summary,description"},
)

print("Status:", resp.status_code)

if resp.status_code == 200:
    issues = resp.json().get("issues", [])
    print(f"Found {len(issues)} issues\n")
    for i in issues:
        print(f"[{i['key']}] {i['fields'].get('summary', '')}")
        print(f"  {get_text(i['fields'].get('description'))}")
        print()
else:
    print("Error:", resp.text[:500])