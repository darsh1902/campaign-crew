# Campaign Crew - Multi agent orchestration system

**Live demo: https://campaign-crew.vercel.app/**

Describe a product, and four AI agents plan a marketing campaign, research competitors, write an Instagram post and review the result. Weak work is sent back to the agent responsible.

Built with LangGraph, FastAPI, React and the OpenAI API.

## The problem

A single AI prompt can write a caption, but it can also invent facts, ignore competitors and never check its own work. Campaign Crew splits the job into roles, and uses ordinary code to check what the AI says.

## How it works

```mermaid
%%{init: {"themeVariables": {"fontFamily": "Arial, sans-serif"}}}%%
flowchart TD
    You([Your product]) --> S[1. Strategist<br/>makes the plan]
    S --> R[2. Researcher<br/>finds competitors]
    R --> C[3. Creator<br/>writes the post]
    C --> A[4. Analyst<br/>reviews the work]
    A --> Done([Finished campaign])
    A -. weak work goes back .-> S
```

Each agent's result fits on one short card:

| Agent | What you get |
|---|---|
| **Marketing Strategist** | Positioning, three key messages, channels and a three-step plan |
| **Competitor Researcher** | Up to three competitors found on the web, with source links, and ways to stand out |
| **Content Creator** | An image and three captions, each with a version for X |
| **Marketing Analyst** | A score out of 100, strengths, and a fix for each problem |

The analyst can send work back to any of the other three agents, twice at most.

**What the code checks, instead of trusting the AI:**

- **Sources:** a web fact is removed if the search never visited its page.
- **Quotes:** competitor claims and quoted problems must match text that really exists.
- **Scores:** the AI answers 20 fixed questions, and the code calculates the score and verdict.

The score describes the quality of the work. It does not predict likes, clicks or sales.

## Privacy

- **Private without an account:** a random ID in a cookie means visitors only see their own campaigns.
- **Deleted after a day:** on the live demo, campaigns are hidden after 24 hours and deleted at the next visit to the site.

## Technology

- **Frontend:** React, JavaScript, Vite, Tailwind CSS
- **Backend:** Python, FastAPI, Pydantic, LangGraph, SQLModel
- **AI:** OpenAI API with structured outputs, web search and image generation
- **Database:** SQLite on your computer, Neon PostgreSQL online

## Run it on your computer

You need Python 3.13, Node.js and an OpenAI API key.

```bash
# Backend
cd backend
python3.13 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env        # then put your OpenAI key in .env
.venv/bin/uvicorn main:app --reload --port 8000
```

```bash
# Frontend, in a second terminal
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. A campaign usually takes about two minutes and uses a little OpenAI credit.

### Settings

These go in `backend/.env`.

| Name | Needed | Meaning |
|---|---|---|
| `OPENAI_API_KEY` | Yes | Your key. Never commit it. |
| `OPENAI_MODEL` | Yes | The model for text |
| `OPENAI_IMAGE_MODEL` | Yes | The model for images |
| `DATABASE_URL` | No | A PostgreSQL address. Without it, SQLite is used. |
| `DAILY_CAMPAIGN_LIMIT` | No | Campaigns in 24 hours, shared by all visitors. Default: 10 with SQLite, 5 with PostgreSQL. |
| `CAMPAIGN_LIFETIME_HOURS` | No | When campaigns are deleted. Default: never with SQLite, 24 with PostgreSQL. |

## API

While the backend runs, http://localhost:8000/docs shows the full documentation. Visitors can only reach their own campaigns.

| Route | What it does |
|---|---|
| `GET /api/health` | Shows that the backend is running |
| `POST /api/campaigns/generate` | Runs the agents. Sends progress, then the result |
| `GET /api/campaigns` | Lists your campaigns |
| `GET /api/campaigns/{id}` | Opens one campaign |
| `DELETE /api/campaigns/{id}` | Deletes one campaign. Not allowed online |
| `POST /api/campaigns/{id}/image` | Creates the image, or returns the saved one |
| `GET /api/campaigns/{id}/image` | Returns the saved image |

## Tests

```bash
backend/.venv/bin/python -m pytest
```

The tests replace the AI with fake answers, so they are free and need no key.

## Screenshots

To be added.

## Future improvements

- **User authentication:** sign-in with Google (OAuth 2.0), team workspaces and role-based access, so campaigns follow users to any device.
- **Background job queue:** run agents in separate workers with Redis, so campaigns survive a closed tab, retry after failures and scale to many users.
- **Agent memory with RAG:** store brand guidelines and past campaigns as embeddings in pgvector, so every new campaign matches the brand.
- **Observability and AI evaluation:** trace every agent's cost, speed and errors with OpenTelemetry, and test prompt changes automatically in CI before release.
- **Human approval and publishing:** pause the LangGraph workflow for a person to approve, then publish through the Instagram and LinkedIn APIs and learn from real results.
