# AI Code Review Bot

A privacy-first GitHub code review bot that performs automated AI code reviews using a **local Mistral model** via [Ollama](https://ollama.com). Source code never leaves your machine — no external AI APIs.

## Features

- Automatic PR reviews triggered by GitHub webhooks
- Manual review endpoints for single PRs or all open PRs
- Local AI inference via Ollama (Mistral by default)
- Consolidated PR review comments via GitHub Pull Request Reviews API
- Structured review output: summary, issue type, severity, explanation, recommendation, suggested fix
- Webhook signature verification (HMAC-SHA256)
- Comprehensive logging and error handling

## Architecture

```
GitHub PR opened/updated
        │
        ▼
POST /webhook/github  ──►  Verify signature
        │
        ▼
Fetch PR files & patch diffs (GitHub API)
        │
        ▼
Send diffs to Ollama (Mistral) ──►  Local inference only
        │
        ▼
Format review ──►  POST consolidated PR review (GitHub Reviews API)
```

## Requirements

- Python 3.11+
- [Ollama](https://ollama.com) installed and running locally
- GitHub Personal Access Token with `repo` scope
- A GitHub repository with webhook access

## Quick Start

### 1. Install Ollama and pull Mistral

```bash
# Install Ollama from https://ollama.com
ollama pull mistral
ollama serve
```

### 2. Clone and set up the project

```bash
cd code-review-bot
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your values:

```env
GITHUB_TOKEN=ghp_your_personal_access_token
GITHUB_OWNER=your-username
GITHUB_REPOSITORY=your-repo
GITHUB_WEBHOOK_SECRET=a_random_secret_string
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=mistral
```

### 4. Run the server

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 5. Configure GitHub Webhook

In your GitHub repository: **Settings → Webhooks → Add webhook**

| Field | Value |
|-------|-------|
| Payload URL | `https://your-server.com/webhook/github` |
| Content type | `application/json` |
| Secret | Same value as `GITHUB_WEBHOOK_SECRET` |
| Events | Pull requests |

For local development, use [ngrok](https://ngrok.com) to expose your server:

```bash
ngrok http 8000
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check (GitHub + Ollama status) |
| `POST` | `/review/pr/{pr_number}` | Manually review a single PR |
| `POST` | `/review/repository` | Review all open PRs |
| `POST` | `/webhook/github` | GitHub webhook receiver |

### Examples

```bash
# Health check
curl http://localhost:8000/health

# Review PR #42
curl -X POST http://localhost:8000/review/pr/42

# Review all open PRs
curl -X POST http://localhost:8000/review/repository
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GITHUB_TOKEN` | Yes | — | GitHub Personal Access Token |
| `GITHUB_OWNER` | Yes | — | Repository owner |
| `GITHUB_REPOSITORY` | Yes | — | Repository name |
| `GITHUB_WEBHOOK_SECRET` | Yes | — | Webhook HMAC secret |
| `OLLAMA_HOST` | No | `http://localhost:11434` | Ollama API URL |
| `OLLAMA_MODEL` | No | `mistral` | Model name |
| `OLLAMA_TIMEOUT_SECONDS` | No | `120` | Request timeout |
| `OLLAMA_MAX_RETRIES` | No | `3` | Retry attempts |
| `MAX_DIFF_CHARS_PER_CHUNK` | No | `12000` | Max diff size per Ollama call |
| `MAX_FILES_PER_PR` | No | `30` | Max files reviewed per PR |
| `LOG_LEVEL` | No | `INFO` | Logging level |

## Project Structure

```
code-review-bot/
├── app/
│   ├── api/
│   │   ├── dependencies.py    # Dependency injection
│   │   └── routes.py          # FastAPI endpoints
│   ├── github/
│   │   ├── client.py          # GitHub REST API client
│   │   └── exceptions.py
│   ├── ollama/
│   │   ├── client.py          # Ollama API client
│   │   └── exceptions.py
│   ├── services/
│   │   ├── review_engine.py   # AI prompt & parsing
│   │   ├── review_workflow.py # End-to-end orchestration
│   │   └── webhook_service.py # Signature verification
│   ├── models/
│   │   ├── config.py          # Pydantic settings
│   │   ├── github.py          # GitHub data models
│   │   └── review.py          # Review data models
│   ├── utils/
│   │   ├── logging.py
│   │   ├── diff_utils.py
│   │   └── formatting.py
│   └── main.py
├── tests/
├── .env.example
├── requirements.txt
└── README.md
```

## Running Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `ollama: error` on `/health` | Ensure Ollama is running: `ollama serve` |
| `model_missing` on `/health` | Pull the model: `ollama pull mistral` |
| `401` on webhook | Verify `GITHUB_WEBHOOK_SECRET` matches GitHub webhook config |
| `401` on review | Check `GITHUB_TOKEN` has `repo` scope and is not expired |
| Review timeout | Increase `OLLAMA_TIMEOUT_SECONDS` or reduce PR size |

## Privacy

All code analysis happens locally on your machine via Ollama. The only external API calls are to GitHub (to fetch diffs and post reviews). No source code is sent to OpenAI, Anthropic, or any other external AI provider.

## License

MIT
