from pathlib import Path

from mcp.server.fastmcp import FastMCP
from pydantic import Field
from mcp.server.fastmcp.prompts import base

mcp = FastMCP("DocumentMCP", log_level="ERROR")

DOCS_DIR = Path(__file__).parent / "docs"


def list_docs() -> list[str]:
    return sorted(p.name for p in DOCS_DIR.iterdir() if p.is_file())


def fetch_doc(doc_id: str) -> str:
    path = DOCS_DIR / doc_id
    if not path.is_file():
        raise ValueError(f"Doc with id {doc_id} not found")
    return path.read_text(encoding="utf-8")


@mcp.tool(
    name="read_doc_contents",
    description="Read the contents of a document and return it as a string.",
)
def read_document(
    doc_id: str = Field(..., description="Id of a document to read"),
) -> str:
    return fetch_doc(doc_id)


@mcp.tool()
def edit_document(
    doc_id: str = Field(..., description="Id of a document to edit"),
    old_str: str = Field(..., description="Text to search for"),
    new_str: str = Field(..., description="Text to replace it with"),
) -> str:
    """Edit a document by replacing the first occurrence of old_str with new_str."""
    path = DOCS_DIR / doc_id
    content = fetch_doc(doc_id)
    if old_str not in content:
        return f"Error: substring '{old_str}' not found in '{doc_id}'"
    path.write_text(content.replace(old_str, new_str, 1), encoding="utf-8")
    return f"Document '{doc_id}' updated."


@mcp.tool()
def list_documents() -> list[str]:
    """List the ids of all available documents."""
    return list_docs()


@mcp.tool()
def search_documents(query: str) -> str:
    """Search all documents for lines containing the query (case-insensitive).

    Returns each matching line prefixed with the document name and line number,
    or a message if nothing is found.
    """
    results = []
    for doc_name in list_docs():
        content = fetch_doc(doc_name)
        for i, line in enumerate(content.splitlines(), start=1):
            if query.lower() in line.lower():
                results.append(f"{doc_name}:{i}: {line.strip()}")
    if not results:
        return f"No matches for '{query}' in any document."
    return "\n".join(results)


@mcp.resource("docs://documents", mime_type="application/json")
def docs_index() -> str:
    import json
    return json.dumps(list_docs())


@mcp.resource("docs://documents/{doc_id}", mime_type="text/plain")
def get_document(doc_id: str) -> str:
    return fetch_doc(doc_id)


@mcp.prompt(
    name="format",
    description="Rewrites the contents of the document in Markdown format.",
)
def format_document(doc_id: str) -> list[base.Message]:
    content = fetch_doc(doc_id)
    return [
        base.UserMessage(
            f"Rewrite the following document in Markdown format:\n\n{content}"
        )
    ]


@mcp.prompt(
    name="summarize",
    description="Summarizes the contents of the document.",
)
def summarize_document(doc_id: str) -> list[base.Message]:
    content = fetch_doc(doc_id)
    return [
        base.UserMessage(f"Summarize the following document:\n\n{content}")
    ]


if __name__ == "__main__":
    mcp.run(transport="stdio")
