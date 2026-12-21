# Hire Me AI

FastAPI service for the portfolio chat. The assistant answers using the candidate's resume.

## Run locally

Set `GROQ_API_KEY` in a local `.env` file. Set `PORTFOLIO_ORIGINS` to a comma separated list of allowed origins, for example `http://localhost:8770,https://harshitaagrawal113.github.io`.

From this directory run `uv run uvicorn backend.main:app --reload --port 8768`.

Set the portfolio's `hire-me-ai-api` meta tag to `http://localhost:8768` for local development. The chat sends a POST request to `/chat` with a JSON object containing `question`.

## Deploy

Host this directory on a Python service with the resume PDF in `backend/`. Start with `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`. Set `GROQ_API_KEY` and `PORTFOLIO_ORIGINS` in the hosting service's environment settings. Set the portfolio meta tag to the HTTPS base URL of the service. Keep the API key on the server.
