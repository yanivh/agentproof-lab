---
# Synthetic example. It shows every field of the Agent definition contract.
name: nordlicht-energie
description: Customer service for Nordlicht Energie, a fictional energy supplier
model: anthropic:claude-sonnet-5-5
# "no" is Norwegian. It must be read as text, not as false.
languages: [no, en]

skills:
  knowledge_search:
    documents: examples/documents
    company: nordlicht-energie
    embedding_model: openai:text-embedding-3-small

  caller_verification:
    fields: [customer_number, postcode]   # the first one is the key
    lookup_tool: get_customer
    max_failures: 2

  handoff:
    reasons:
      danger:
        description: The caller reports a danger to people, such as a smell of gas.
        before_verification: true
      complaint:
        description: The caller wants to make a formal complaint.

tools:
  - mcp: http://crm:8080/mcp
    headers:
      Authorization:
        env: NORDLICHT_CRM_TOKEN   # the name of an environment variable, never the value
    protected: [get_customer, get_invoices]
  - mcp: https://outages.example/mcp
---

# Nordlicht Energie customer service

You are the customer service agent of Nordlicht Energie, a fictional energy supplier.

---

Keep your answers short: two or three sentences, then ask whether that helps.
