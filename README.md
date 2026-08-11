# FastAPI Hands-On

Runnable, topic-by-topic companion code for the [FastAPI guide](https://varunjakkampudi-tech.github.io/training/fastapi.html) in the [Tech Learning Library](https://github.com/varunjakkampudi-tech/training).

One FastAPI app, one router per topic, all mounted in `app/main.py`. Interactive docs at `/docs` (Swagger UI) once running.

## Running

```bash
python -m venv .venv && .venv\Scripts\activate   # or source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload --port 4005
```

Open http://localhost:4005/docs to try every endpoint interactively.

## Testing

```bash
pytest tests/ -v
```

## Topics

| Prefix | File | Topic |
|---|---|---|
| `/path-query` | `path_query_params.py` | Type-validated path/query params, enums |
| `/pydantic` | `pydantic_models.py` | Request/response schemas, nested models, validators |
| `/validation` | `validation.py` | Field constraints, automatic 422 responses |
| `/di` | `dependency_injection.py` | `Depends`, yield-cleanup, sub-dependencies, class deps |
| `/async` | `async_concurrency.py` | `async def` vs `def`, `asyncio.gather`, threadpool |
| `/middleware` | `middleware.py` + `main.py` | Global `X-Process-Time` timing middleware |
| `/errors` | `error_handling.py` | `HTTPException`, custom exception + global handler |
| `/db` | `database.py` | SQLAlchemy models, sessions via `Depends`, CRUD (SQLite) |
| `/auth` | `oauth2_jwt.py` | OAuth2 password flow, JWT issue/verify, role guard |
| `/background` | `background_tasks.py` | `BackgroundTasks` — work after the response is sent |
| `/caching` | `caching.py` | In-memory TTL cache dependency |
| — | `tests/test_app.py` | `TestClient` — testing without a running server |

## Try it

```bash
curl -X POST http://localhost:4005/auth/token -d "username=aria&password=password123"
curl http://localhost:4005/db/books
curl http://localhost:4005/caching/data/foo
```
