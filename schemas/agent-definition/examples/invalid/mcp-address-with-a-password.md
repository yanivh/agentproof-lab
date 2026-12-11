---
name: skeleton
description: A small agent with one MCP server.
model: anthropic:claude-haiku-5-5
languages: [en]
tools:
  # Synthetic user name and password. An address never holds a secret: it is printed at start.
  - mcp: http://synthetic-user:synthetic-password-1234@crm:8080/mcp
---

You help the callers of a fictional company. Keep your answers short.
