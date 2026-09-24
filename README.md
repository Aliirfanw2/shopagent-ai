# 🛍 ShopAgent

AI-powered customer support agent built with **LangGraph, LangChain, FastAPI, PostgreSQL, RAG, and React**.

ShopAgent can understand customer requests, check and modify orders through tools, search company policies using RAG, maintain short-term conversation memory, and request human approval before sensitive actions such as order cancellation.

---

## ✨ Features

- 🤖 AI customer support agent
- 🧠 LangGraph-based agent workflow
- 🔧 Tool calling
- 📦 Order status lookup
- ➕ Create new orders
- ❌ Order cancellation
- 📚 RAG-based company policy search
- 🧾 Refund, return, shipping, and FAQ knowledge
- 🧠 Short-term conversation memory
- 👤 Human-in-the-loop approval
- ⚡ FastAPI backend
- 💬 React chat interface
- ✍️ Typewriter-style AI responses
- 🗄️ PostgreSQL database support
- 🪶 SQLite fallback for local development

---

# 🏗️ Architecture

```text
                    ┌─────────────────────┐
                    │    React Frontend   │
                    │      Chat UI        │
                    └──────────┬──────────┘
                               │
                               │ HTTP
                               ▼
                    ┌─────────────────────┐
                    │     FastAPI API     │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │    LangGraph Agent  │
                    └──────────┬──────────┘
                               │
                ┌──────────────┼──────────────┐
                │              │              │
                ▼              ▼              ▼
          Order Tools       RAG Tool       Memory
                │              │              │
                ▼              ▼              ▼
           PostgreSQL      Policy Docs    Checkpointer