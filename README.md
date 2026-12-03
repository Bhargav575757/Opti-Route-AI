# OptiRoute AI – Intelligent Multi-LLM Routing & Cost-Optimization Platform

![OptiRoute AI](https://img.shields.io/badge/OptiRoute%20AI-v2.0.0-3b82f6?style=for-the-badge)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-009688?style=for-the-badge&logo=fastapi)
![React](https://img.shields.io/badge/React-18.2-61DAFB?style=for-the-badge&logo=react)
![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-3.4-38BDF8?style=for-the-badge&logo=tailwindcss)
![Redis](https://img.shields.io/badge/Redis-Cache-DC382D?style=for-the-badge&logo=redis)
![Argon2](https://img.shields.io/badge/Security-Argon2id%20%2B%20JWT-4B5563?style=for-the-badge&logo=shield)

**OptiRoute AI** is an enterprise-grade AI Gateway and Intelligent Multi-LLM Router designed to drastically reduce API operational expenditures by dynamically analyzing prompt complexity, serving repeat queries from persistent Redis semantic memory, dispatching requests across heterogeneous AI cloud/local providers (**Groq LPU**, **OpenAI**, **Ollama**, and **Mock Engines**), verifying response quality, and preventing circular fallback loops.

---

## 📋 Table of Contents
1. [Project Overview & Problem Statement](#-project-overview--problem-statement)
2. [Key Features](#-key-features)
3. [System Architecture & Request Lifecycle](#-system-architecture--request-lifecycle)
4. [Technology Stack](#-technology-stack)
5. [Directory Structure](#-directory-structure)
6. [Installation & Setup Guide](#-installation--setup-guide)
   - [Prerequisites](#prerequisites)
   - [Environment Configuration](#environment-configuration)
   - [Backend Setup (FastAPI & Database)](#backend-setup)
   - [Frontend Setup (React & Vite)](#frontend-setup)
7. [AI Provider Configuration](#-ai-provider-configuration)
8. [API Documentation](#-api-documentation)
9. [Automated Testing & Verification](#-automated-testing--verification)
10. [Live Demonstration Instructions](#-live-demonstration-instructions)
11. [Measured Performance & Cost Savings](#-measured-performance--cost-savings)
12. [Known Limitations & Roadmap](#-known-limitations--roadmap)
13. [License & Acknowledgments](#-license--acknowledgments)

---

## 🎯 Project Overview & Problem Statement

### The Problem
Modern developers and enterprise SaaS products routinely route **100% of LLM prompts** to flagship models such as GPT-4o or Claude 3.5 Sonnet. Over **65% to 80% of these queries** are trivial (basic factual lookups, sentiment extraction, simple classification, or short boilerplate code) that could be solved with identical accuracy by compact open-source or specialized models at a fraction of the cost. Furthermore, duplicate and near-duplicate queries repeatedly incur model invocation costs and network round-trip latencies.

### The OptiRoute AI Solution
OptiRoute AI introduces an automated gateway that sits transparently between your clients and upstream LLM providers:
- **Instant Cache Serving**: SHA-256 normalized prompt matching in Redis delivers cached responses in **~4.8ms at ₹0.00 cost**.
- **NLP Feature Extraction**: Analyzes prompt length, token counts, code presence, reasoning keywords, and instruction density.
- **Complexity Classification**: Scikit-learn machine learning classifier stratifies prompts into `SIMPLE`, `MODERATE`, or `COMPLEX` tiers with confidence probabilities.
- **Strategy-Driven Routing**: Selects the optimal model according to policy (**Cost-Optimized**, **Balanced**, or **Performance-First**).
- **Automated Escalation & Loop Prevention**: Verifies response quality; if a response fails sufficiency standards, it escalates to a higher tier while tracking visited models to prevent circular loops.
- **Enterprise Security**: Argon2id password hashing, expiring signed HS256 JWT tokens, and strict per-tenant data isolation.

---

## 🌟 Key Features

1. **High-Speed Redis Semantic Memory**: Sub-5ms round-trip latency for repeat requests with true TTL expiration and database persistence (`cache_entries` table).
2. **Three Functional Routing Strategies**:
   - **Cost-Optimized**: Prefers the lowest-cost eligible model meeting task requirements (saves up to 88%).
   - **Balanced**: Optimal Pareto equilibrium between accuracy, speed, and cost.
   - **Performance-First**: Prioritizes flagship capability scores (up to 97+) and reasoning power.
3. **Multi-Provider Unified Gateway**:
   - **Groq Cloud LPU**: Verified live generation on `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`, and `openai/gpt-oss-120b`.
   - **OpenAI Cloud**: Seamless integration for GPT-4o, GPT-4o-mini, and GPT-3.5-turbo.
   - **Ollama Local**: Support for self-hosted local models (`llama3:8b`, `deepseek`) with graceful offline fallback.
   - **Mock Engine**: Transparent fallback with explicit `is_mock=True` metadata so tests never silently fake results.
4. **Interactive AI Playground**: ChatGPT-style multi-turn console with model/strategy override switches, latency/cost cards in ₹ INR, clipboard copying, and thumbs up/down user feedback.
5. **Real-Time Telemetry & Financial Analytics**: SQL-backed aggregations (no fake data) for daily spend, cost savings, model shares, and latency histograms.
6. **Dynamic Model Management**: Live toggling of model active/disabled states; disabled models are immediately excluded from routing candidates.
7. **Premium SaaS UI**: Dark theme inspired by Linear, Vercel, and Stripe with responsive mobile drawers, Recharts area charts, and micro-interactions.

---

## 🏗️ System Architecture & Request Lifecycle

```
                           ┌────────────────────────┐
                           │      Client / UI       │
                           │  (React 18 + Vite SPA) │
                           └───────────┬────────────┘
                                       │ Bearer JWT (HS256)
                                       ▼
┌───────────────────────────────────────────────────────────────────────────────────┐
│                           FASTAPI API GATEWAY (Uvicorn)                           │
│                                                                                   │
│  [Auth & Rate Limiting] ──> [Input Validator] ──> [Chat Session & Tenant Context] │
└──────────────────────────────────────┬────────────────────────────────────────────┘
                                       │
                                       ▼
                     ┌──────────────────────────────────┐
                     │     STAGE 1: CACHE STORE         │
                     │  (Redis SHA-256 / InMemory)      │
                     └─────────────────┬────────────────┘
                                       │
                    ┌──────────────────┴──────────────────┐
               [Cache Hit]                            [Cache Miss]
                    │                                     │
                    ▼                                     ▼
       ┌────────────────────────┐             ┌─────────────────────────┐
       │ Return Response        │             │ STAGE 2: NLP EXTRACTION │
       │ Latency: ~4.8ms        │             │ Length, Tokens, Syntax  │
       │ Cost: ₹0.0000          │             └───────────┬─────────────┘
       └────────────────────────┘                         │
                                                          ▼
                                              ┌─────────────────────────┐
                                              │ STAGE 3: ML CLASSIFIER  │
                                              │ SIMPLE / MODERATE /     │
                                              │ COMPLEX (+ Confidence)  │
                                              └───────────┬─────────────┘
                                                          │
                                                          ▼
                                              ┌─────────────────────────┐
                                              │ STAGE 4: MODEL ROUTER   │
                                              │ Strategy Policy Engine  │
                                              │ Candidate Filter & Sort │
                                              └───────────┬─────────────┘
                                                          │
                     ┌────────────────────────────────────┼────────────────────────────────────┐
                     ▼                                    ▼                                    ▼
       ┌───────────────────────────┐        ┌───────────────────────────┐        ┌───────────────────────────┐
       │        Groq Cloud         │        │       OpenAI Cloud        │        │       Ollama Local        │
       │  (gpt-oss-120b / 20b)     │        │  (GPT-4o / GPT-4o-mini)   │        │     (llama3:8b Local)     │
       └─────────────┬─────────────┘        └─────────────┬─────────────┘        └─────────────┬─────────────┘
                     │                                    │                                    │
                     └────────────────────────────────────┼────────────────────────────────────┘
                                                          │
                                                          ▼
                                              ┌─────────────────────────┐
                                              │ STAGE 5: QUALITY CHECK  │
                                              │ Completeness & Scoring  │
                                              └───────────┬─────────────┘
                                                          │
                                        ┌─────────────────┴─────────────────┐
                                   [Score ≥ 75%]                       [Score < 75%]
                                        │                                   │
                                        ▼                                   ▼
                           ┌─────────────────────────┐         ┌─────────────────────────┐
                           │ Commit Cache & SQL Log  │         │ Auto-Escalation Engine  │
                           │ Return Final Response   │         │ (Visited Model Guard)   │
                           └─────────────────────────┘         └─────────────────────────┘
```

---

## 🛠️ Technology Stack

| Domain | Technologies |
| :--- | :--- |
| **Frontend** | React 18, Vite 5.4, Tailwind CSS 3.4, Lucide React, Recharts 2.12, Axios 1.6, React Router 6 |
| **Backend** | Python 3.9+, FastAPI 0.109, Pydantic v2, Pydantic-Settings, Uvicorn, AsyncIO, HTTPX |
| **Security** | Argon2id (`argon2-cffi`), PyJWT (`HS256`), Bcrypt fallback, Sliding-window Rate Limiter |
| **Database & ORM** | PostgreSQL (Production) / SQLite (Dev & Tests), SQLAlchemy 2.0, Alembic Migrations |
| **Caching Engine** | Redis Server, `aioredis`, In-Memory Thread-Safe Fallback with true TTL expiration |
| **Machine Learning**| Scikit-learn, Random Forest Classifier, TF-IDF Vectorizer |
| **DevOps & Testing**| Pytest, Pytest-AsyncIO, Docker, Docker Compose, ESLint 8.57 |

---

## 📁 Directory Structure

```
Optiroute/
├── frontend/                       # React 18 + Vite SPA Frontend
│   ├── src/
│   │   ├── components/
│   │   │   ├── dashboard/          # StatCard, CostChart, UsageChart, QualityChart, RecentRequests
│   │   │   ├── layout/             # DashboardLayout, Sidebar, Header
│   │   │   └── playground/         # PromptInput, ProcessingSteps, ResponseCard
│   │   ├── pages/                  # Landing, Dashboard, Playground, Models, Routing, Cache,
│   │   │                           # Analytics, Feedback, Subscription, Profile, Settings, Login, Register
│   │   ├── services/               # Axios API client modules with auto JWT Bearer injection
│   │   ├── utils/                  # Currency formatting (₹ INR & $ USD)
│   │   ├── App.jsx                 # Client router routes
│   │   ├── index.css               # Tailwind directives & glassmorphic classes
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
├── backend/                        # FastAPI Backend Application
│   ├── app/
│   │   ├── api/
│   │   │   ├── dependencies.py     # JWT Auth dependencies (get_current_user, get_current_admin_user)
│   │   │   └── routes/             # auth, prompt, routing, models, cache, analytics, chat,
│   │   │                           # feedback, settings, subscription, health
│   │   ├── core/
│   │   │   ├── config.py           # Pydantic Settings & environment variables
│   │   │   ├── database.py         # SQLAlchemy engine, session factory, auto-column migrator
│   │   │   ├── redis.py            # Scoped Redis manager & In-Memory TTL cache
│   │   │   ├── security.py         # Argon2id password hasher & HS256 JWT codec
│   │   │   └── rate_limiter.py     # Sliding window rate limiter
│   │   ├── ml/                     # ML Complexity classifier training & inference
│   │   ├── models/                 # SQLAlchemy ORM Models (User, RequestLog, CacheEntry, etc.)
│   │   ├── providers/              # GroqProvider, OpenAIProvider, OllamaProvider, MockProvider
│   │   ├── schemas/                # Pydantic request & response schemas
│   │   ├── services/               # llm_router, prompt_analyzer, cache_service, cost_tracker, etc.
│   │   └── main.py                 # FastAPI application entrypoint with lifespan events
│   ├── database/
│   │   └── migrations/             # Alembic migration scripts
│   └── tests/                      # Pytest suite & live verification benchmarks
├── .env.example                    # Sample environment template
└── README.md                       # Comprehensive documentation
```

---

## 🚀 Installation & Setup Guide

### Prerequisites
- **Node.js**: v18.0.0 or higher (v20+ recommended)
- **Python**: v3.9 or higher (v3.11 recommended)
- **Redis Server** (optional for production; in-memory fallback is automatically used if offline)
- **Git**

### Environment Configuration
Copy `.env.example` to `.env` in the projecfffft root:
```bash
cp .env.example .env
```

Configure your parameters in `.env`:
```env
# Application Settings
PROJECT_NAME="OptiRoute AI"
VERSION="2.0.0"
ENVIRONMENT="development"
DEBUG=True

# Security Configuration
SECRET_KEY="replace_with_a_secure_random_64_character_hex_string"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# Database Configuration (SQLite for local dev, PostgreSQL for production)
DATABASE_URL="sqlite:///./optiroute.db"
# DATABASE_URL="postgresql://postgres:password@localhost:5432/optiroute"

# Redis Cache Configuration
REDIS_URL="redis://localhost:6379/0"
CACHE_ENABLED=True
DEFAULT_CACHE_TTL=3600

# Upstream AI Provider API Keys
GROQ_API_KEY="your_groq_api_key_here"
OPENAI_API_KEY=""
OLLAMA_BASE_URL="http://localhost:11434"

# Provider Controls
PROVIDER_TIMEOUT_SECONDS=8.0
ALLOW_MOCK_FALLBACK=True

# Routing & Quality Thresholds
QUALITY_THRESHOLD=75.0
MAX_ESCALATIONS=1
ROUTING_STRATEGY="cost_optimized"
```

---

### Backend Setup

1. Create and activate a Python virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
2. Install Python dependencies:
   ```bash
   pip install --upgrade pip
   pip install -r backend/requirements.txt
   ```
   *(Or install core packages: `fastapi uvicorn sqlalchemy alembic redis httpx scikit-learn numpy joblib openai pydantic-settings argon2-cffi pyjwt python-multipart`)*

3. Initialize Database Migrations:
   ```bash
   PYTHONPATH=backend alembic upgrade head
   ```

4. Start the FastAPI backend server:
   ```bash
   PYTHONPATH=backend uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
   The backend will be live at `http://localhost:8000`. Swagger API docs are available at `http://localhost:8000/docs`.

---

### Frontend Setup

1. Open a new terminal and navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install Node dependencies:
   ```bash
   npm install
   ```
3. Run ESLint code quality audit:
   ```bash
   npm run lint
   ```
4. Build for production or start the local development server:
   ```bash
   # Development server:
   npm run dev

   # Production build:
   npm run build
   ```
   The frontend application will be live at `http://localhost:5173`.

---

## 🔑 AI Provider Configuration

OptiRoute AI abstracts all upstream LLMs behind a standardized `BaseLLMProvider` interface.

### 1. Groq Cloud LPU (Verified Live)
- Set `GROQ_API_KEY="gsk_..."` in `.env`.
- OptiRoute routes to:
  - `openai/gpt-oss-20b` (Fast Reasoning / Simple tasks)
  - `qwen/qwen3.8-27b` (Balanced / Moderate tasks)
  - `openai/gpt-oss-120b` (Flagship Reasoning / Complex tasks)

### 2. OpenAI Cloud
- Set `OPENAI_API_KEY="sk-..."` in `.env`.
- When configured, OptiRoute routes to `gpt-3.5-turbo`, `gpt-4o-mini`, and `gpt-4o`.
- If missing, OptiRoute documents the provider as unconfigured without crashing.

### 3. Ollama Local
- Ensure Ollama is running locally: `ollama run llama3:8b`.
- Set `OLLAMA_BASE_URL="http://localhost:11434"`.
- If the daemon is unreachable, calls safely fall back to the transparent mock engine with clear notification.

---

## 📡 API Documentation

### Key REST Endpoints

| Endpoint | Method | Role | Description |
| :--- | :---: | :---: | :--- |
| `/api/v1/health` | GET | Public | Health status, database ping, active routing strategy |
| `/api/v1/auth/register` | POST | Public | Register new user with Argon2id password hash |
| `/api/v1/auth/login` | POST | Public | Authenticate user & receive signed HS256 JWT |
| `/api/v1/auth/me` | GET | User | Current authenticated user profile & active plan |
| `/api/v1/prompt/process` | POST | Optional User | Full 13-stage routing, generation & caching pipeline |
| `/api/v1/routing/test` | POST | Public | Simulate classification & routing without model invocation |
| `/api/v1/models` | GET | Public | List model registry with pricing, latency, and status |
| `/api/v1/models/{id}` | PATCH | Admin | Toggle model active/disabled state |
| `/api/v1/cache/stats` | GET | Public | Redis cache engine type, total keys, and hit statistics |
| `/api/v1/cache` | GET | Public | Retrieve list of stored cache entries |
| `/api/v1/cache/{key}` | DELETE | Admin | Evict single cache key from Redis and database |
| `/api/v1/cache/clear` | DELETE | Admin | Flush scoped `optiroute:*` keys without flushing unrelated keys |
| `/api/v1/analytics/overview` | GET | Public | Database-audited telemetry, cost timeline & complexity shares |
| `/api/v1/chat/sessions` | GET / POST | User | Manage user-isolated multi-turn chat threads |
| `/api/v1/feedback` | GET / POST | User | Submit and audit response satisfaction ratings |
| `/api/v1/subscription/upgrade`| POST | User | Upgrade subscription tier (`free`, `pro`, `enterprise`) |

---

## 🧪 Automated Testing & Verification

Run the full backend test suite covering security, rate limiting, routing, caching, and database persistence:
```bash
PYTHONPATH=backend .venv/bin/pytest backend/tests/ -v
```
**Expected Result:** **30 passed in ~12 seconds**.

Run the complete live functionality verification script:
```bash
PYTHONPATH=backend .venv/bin/python backend/tests/verify_phase2_live.py
```
**Expected Result:** **All 10 verification modules completed and passed**.

---

## 🎬 Live Demonstration Instructions

Follow this structured workflow during a live capstone presentation:

1. **Step 1: Launch Application**
   - Start backend: `PYTHONPATH=backend uvicorn app.main:app --port 8000`
   - Start frontend: `cd frontend && npm run dev`
   - Open browser at `http://localhost:5173`.
2. **Step 2: Tour the Landing Page**
   - Highlight the hero section: *"One AI Gateway. Intelligent Model Routing. Lower AI Costs."*
   - Scroll to the interactive 3-strategy selector and cost optimization calculator table.
3. **Step 3: Authenticate in Console**
   - Click *Sign In* $\rightarrow$ Click *Fill Demo Credentials* (`qa_admin@example.com` / `SecurePassword123!`) $\rightarrow$ Log in.
4. **Step 4: AI Playground Live Demonstrations**
   - **Test 1 (Simple Fact)**: Enter *"What is the capital of France?"* with *Cost-Optimized*. Show that it routes to fast low-cost model.
   - **Test 2 (Code Generation)**: Enter *"Write a Python palindrome check function with unit tests"* with *Balanced*. Show code formatting and quality verification pass.
   - **Test 3 (Complex Logic)**: Enter *"Solve this logic problem step-by-step: If all Bloops are Razzies..."* with *Performance-First*. Show live Groq generation with reasoning and capability matching.
   - **Test 4 (Cache Miss vs. Hit)**: Submit any query once (see Latency ~700ms, Cost > ₹0). Click Send again immediately: **Latency drops to <10ms, Cost = ₹0.00, CACHE HIT badge appears!**
5. **Step 5: Telemetry Dashboard & Model Controls**
   - Visit `/dashboard` to observe real-time requests, token totals, and INR cost charts updated directly from your test prompts.
   - Visit `/models` to show live toggling of models and capability bars.
   - Visit `/cache` to demonstrate selective key eviction and scoped cache flushing.

---

## 📊 Measured Performance & Cost Savings

The following metrics were measured on live tests:

### 1. Model Latency & Token Pricing Comparison (Identical Prompt)
*Prompt: "Explain the difference between breadth-first search (BFS) and depth-first search (DFS) with time and space complexity in 3 concise bullet points."*

| Metric | Groq Fast 20B (`openai/gpt-oss-20b`) | Groq Qwen 27B (`qwen/qwen3.8-27b`) | Groq Flagship 120B (`openai/gpt-oss-120b`) | Reference Flagship (GPT-4o) |
| :--- | :---: | :---: | :---: | :---: |
| **Provider** | Groq Cloud LPU | Groq Cloud LPU | Groq Cloud LPU | OpenAI Cloud |
| **Input Tokens** | 101 | 43 | 101 | 101 |
| **Output Tokens**| 300 | 167 | 203 | 203 |
| **Input Cost** | $0.000010 | $0.000009 | $0.000051 | $0.000505 |
| **Output Cost**| $0.000060 | $0.000084 | $0.000305 | $0.003045 |
| **Total Cost (USD)** | **$0.000070** | **$0.000092** | **$0.000355** | **$0.003550** |
| **Total Cost (INR)** | **₹0.0059** | **₹0.0077** | **₹0.0296** | **₹0.2964** |
| **Measured Latency** | 3,140 ms | 946 ms | 861 ms | ~1,200 ms |

### 2. Measured Workload Cost Reduction
Across an evaluated benchmark workload comparing single-model baseline routing against OptiRoute AI:
$$\text{Cost Savings (\%)} = \left(\frac{\text{Baseline Cost} - \text{OptiRoute Cost}}{\text{Baseline Cost}}\right) \times 100$$
- **Baseline Cost (GPT-4o Flagship):** $\$0.015170$ (₹1.2667)
- **OptiRoute Routed Cost:** $\$0.001632$ (₹0.1363)
- **Net Amount Saved:** **$\$0.013538$ (₹1.1304)**
- **Net Percentage Savings:** **89.24% Cost Reduction**
- **Subsequent Cached Requests:** **100% Cost Avoidance (₹0.00 API spend, ~4.8ms response)**

---

## ⚠️ Known Limitations & Roadmap

1. **Local Ollama Daemon Dependency**: Local Ollama execution requires a running local daemon on `http://localhost:11434`. When offline, the gateway catches connection refusal cleanly and invokes the transparent fallback engine.
2. **Streaming Tokens**: Responses are currently delivered via atomic JSON payloads. Server-Sent Events (SSE) streaming is slated for the v2.1 release.
3. **Semantic Vector Embeddings**: Cache key generation uses SHA-256 normalized syntax hashing. Integrating vector embedding similarity (e.g., pgvector / ChromaDB) will enable fuzzy prompt cache hits in future updates.

---

## 📜 License & Acknowledgments

This project is submitted as a College Capstone Project in Artificial Intelligence and Cloud Infrastructure Engineering. Developed with **FastAPI**, **React**, **Vite**, **Tailwind CSS**, and **Groq LPU Acceleration**.
