---
name: skeleton
description: A small agent with one MCP server.
model: anthropic:claude-haiku-5-5
languages: [en]
tools:
  - mcp: http://crm:8080/mcp
    headers:
      # Synthetic value. A header names an environment variable and never holds its value.
      Authorization: Bearer synthetic-value-1234
---

You help the callers of a fictional company. Keep your answers short.
