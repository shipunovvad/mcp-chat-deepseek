> **Проект первый MCP на Linux** — учебный архив.
> Развитие идей продолжено в отдельном проекте «Пилот Квант Фаберже».
> Репозиторий оставлен для истории: это исходный чат с документами на DeepSeek
> до объединения с агентской сетью.

# MCP Document Chat — DeepSeek edition

MCP Chat is a command-line application that enables interactive chat capabilities
with AI models through the Model Context Protocol. This is a fork of the original
course project, translated from the Anthropic API to DeepSeek via a custom adapter
(message format and tool_calls conversion).

## Features

- Reading and editing documents (`read_doc_contents`, `edit_document` tools);
- Document listing (`list_documents` tool, `docs://documents` resource);
- Prompts: `/format` — reformat a document to Markdown, `/summarize` — concise summary;
- Mention a document with `@filename` to load its contents into context.

## Prerequisites

- Python 3.9+
- [uv](https://docs.astral.sh/uv/)
- DeepSeek API key

## Setup

1. Copy the example environment file and add your key:

```bash
cp .env.example .env
```

2. Edit `.env` and set:

```
DEEPSEEK_MODEL="deepseek-chat"
DEEPSEEK_API_KEY="your key here"
```

3. Install dependencies and run:

```bash
uv sync
uv run main.py
```

## Project structure

- `main.py` — entry point, starts the chat;
- `mcp_client.py` — MCP client;
- `mcp_server.py` — document server (tools / resources / prompts);
- `core/` — project core:
  - `chat.py` — chat loop with tool call handling;
  - `claude.py` — original Anthropic adapter;
  - `deepseek.py` — DeepSeek adapter (message and tool_calls conversion);
  - `tools.py` — tool execution via MCP client;
  - `cli.py`, `cli_chat.py` — command-line interface.
