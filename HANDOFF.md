# MoinSystems AI Chatbot - Project Handoff & Documentation

## 1. System Overview
MoinSystems AI Chatbot is an end-to-end, production-ready AI assistant featuring:
- **Backend:** FastAPI with asynchronous endpoints, security/sanitization middleware, and rate-limiting.
- **Vector Search & RAG:** PostgreSQL with `pgvector` extension, embedding retrieval, and Excel-driven evaluation suite.
- **Frontend:** React, Vite, and Tailwind CSS responsive chat widget.
- **Automation & Integrations:** n8n workflow pipelines, lead capture, and notification handlers.

---

## 2. Tech Stack & Requirements
- **Python:** 3.12+
- **Node.js:** 18+ (for frontend build)
- **Dependency Management:** `uv` / `pip` (`requirements.txt`)
- **Database:** PostgreSQL with `pgvector`

---

## 3. Local Development Setup

### Step 1: Clone and Configure Environment
Copy `.env.example` to `.env` and configure your local keys:
```bash
cp .env.example .env