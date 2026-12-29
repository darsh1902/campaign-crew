# Campaign Crew

**A multi-agent marketing team built with LangGraph, FastAPI, React and the OpenAI API.**

You describe a product. Four AI agents plan a campaign, research competitors, write an Instagram post and review the result. If the review finds weak work, it goes back to the agent responsible.

## The problem

A single AI prompt can write a caption, but it also invents facts, ignores competitors and never checks its own work. Campaign Crew splits the job into roles, and uses ordinary code to check what the AI says.

## How it works

```mermaid
flowchart TD
    UI[React website] -->|REST| API[FastAPI]
    API --> S[1. Marketing Strategist]
    S --> R[2. Competitor Researcher]
    R --> C[3. Content Creator]
    C --> A[4. Marketing Analyst]
    A -->|weak work, two rounds at most| S
    A --> DB[(Saved campaign)]
    S & R & C & A -.-> OpenAI[OpenAI API]
```

| Agent | Job |
|---|---|
| **Marketing Strategist** | Positioning, key messages, channels and plan |
| **Competitor Researcher** | Searches the web and compares the product, with source links |
| **Content Creator** | Three to five Instagram captions, versions for X, and an image |
| **Marketing Analyst** | Scores the campaign and requests revisions from the right agent |

What the code checks, instead of trusting the AI:

- **Sources:** a web fact is removed if the search never visited its page.
- **Quotes:** competitor claims and reported weaknesses must quote text that really exists.
- **Scores:** the AI answers 20 fixed questions. The code calculates the scores and the verdict.
- **Limits:** two revision rounds, a time limit for each campaign, and a daily campaign limit.

The scores describe the quality of the work. They do not predict likes, clicks or sales.

## Technology

- **Frontend:** React, JavaScript, Vite, Tailwind CSS
- **Backend:** Python, FastAPI, Pydantic, LangGraph, SQLModel
- **AI:** OpenAI API with structured outputs, web search and image generation
- **Database:** SQLite on your computer, PostgreSQL online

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

Open http://localhost:5173. A campaign makes 5 AI requests, or up to 13 with two full revision rounds, plus one image.

### Settings

These go in `backend/.env` on your computer, or in the host's settings online.

| Name | Needed | Meaning |
|---|---|---|
| `OPENAI_API_KEY` | Yes | Your key. Never commit it. |
| `OPENAI_MODEL` | Yes | The model for text |
| `OPENAI_IMAGE_MODEL` | Yes | The model for images |
| `APP_PASSWORD` | Online | The shared password. Online, the app stays locked without it. |
| `DATABASE_URL` | Online | The PostgreSQL address |
| `DAILY_CAMPAIGN_LIMIT` | No | Campaigns in 24 hours. The default is 10. |

## API

All routes except health need the password when one is set, as `Authorization: Bearer <password>`, with special characters URL-encoded. While the backend runs, http://localhost:8000/docs shows the full documentation.

| Route | What it does |
|---|---|
| `GET /api/health` | Shows that the backend is running |
| `GET /api/session` | Checks the password |
| `POST /api/campaigns/generate` | Runs the agents. Sends progress and then the result, one JSON object per line |
| `GET /api/campaigns` | Lists saved campaigns |
| `GET /api/campaigns/{id}` | Opens one campaign |
| `DELETE /api/campaigns/{id}` | Deletes one campaign and its image |
| `POST /api/campaigns/{id}/image` | Creates the image, or returns the saved one |
| `GET /api/campaigns/{id}/image` | Returns the saved image |

## Tests

```bash
backend/.venv/bin/python -m pytest
```

The tests replace the AI with fake answers, so they are free and need no key. The `backend/check_*.py` scripts make small real requests, which cost a little.

## Deploy to Vercel

`vercel.json` puts the website and the backend in one Vercel project.

1. Import the GitHub repository in Vercel.
2. Connect a Neon PostgreSQL database, which provides `DATABASE_URL`.
3. Add the other settings from the table above.
4. Deploy.

## Screenshots

To be added.

## Future improvements

- Reels and YouTube scripts, LinkedIn posts and ad concepts, each made on request
- Product photo upload, so that images show the real product
- User accounts instead of one shared password
