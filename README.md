# FastAPI Hands-On

Runnable, topic-by-topic companion code for the [FastAPI guide](https://varunjakkampudi-tech.github.io/training/fastapi.html) in the [Tech Learning Library](https://github.com/varunjakkampudi-tech/training).

One FastAPI app, one router per topic, all mounted in `app/main.py`. Interactive docs at `/docs` (Swagger UI) once running. See the [runtime flow and verification guide](docs/runtime-flow.md) for the request path, SQLite lifecycle, cache, and background-task boundaries.

## Run the local lab

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 4005
```

On macOS or Linux, use `./.venv/bin/python` in place of the Windows executable path. Open [Swagger UI](http://localhost:4005/docs). Start with path/query validation, then compare [request validation](app/topics/validation.py) and [dependency injection](app/topics/dependency_injection.py).

The [database example](app/topics/database.py) uses a local SQLite file, `handson.db`, relative to the directory from which you launch the app. The app creates it during startup, not when Python imports it, and disposes its database engine at shutdown. No PostgreSQL instance is needed. Use disposable data; this is a teaching lab.

The [async example](app/topics/async_concurrency.py) contrasts sequential awaits,
concurrent I/O waits, and a synchronous route offloaded to a worker thread.
Reported times are illustrative, not guarantees. The threading example keeps
work off the event-loop thread but is not a promise of CPU parallelism. The
request tests verify scheduling and thread placement without elapsed-time
thresholds.

The dependency lesson uses FastAPI 0.110–0.115, where a dependency's
`yield` cleanup runs before the app sends the response. The test observes
ASGI response events to verify that order; `TestClient` returning a complete
response on its own does not reveal it. Default cleanup timing changed in
FastAPI 0.118.0, so check the version before using a dependency from a streaming
response. See [FastAPI's dependency lifecycle notes](https://fastapi.tiangolo.com/advanced/advanced-dependencies/#dependencies-with-yield-and-streamingresponse-technical-details).

## Tests

Run `.\.venv\Scripts\python.exe -m pytest tests/ -v` from the repository root, or use the equivalent environment interpreter on macOS or Linux. [TestClient tests](tests/test_app.py) call [the app](app/main.py) directly; Uvicorn does not need to be running. The [database tests](tests/test_database.py) start the app with a temporary SQLite file and exercise the HTTP routes without using `handson.db`.

## Topics

| Prefix | File | Topic |
|---|---|---|
| `/path-query` | `path_query_params.py` | Type-validated path/query params, enums |
| `/pydantic` | `pydantic_models.py` | Request/response schemas, nested models, validators |
| `/validation` | `validation.py` | Field constraints, automatic 422 responses |
| `/di` | `dependency_injection.py` | `Depends`, yield-cleanup, sub-dependencies, class deps |
| `/async` | `async_concurrency.py` | `async def` vs `def`, `asyncio.gather`, threadpool |
| `/middleware` | `middleware.py` + `main.py` | Global `X-Process-Time` header; does not measure full streaming duration |
| `/errors` | `error_handling.py` | `HTTPException`, custom exception + global handler |
| `/db` | `database.py` | SQLAlchemy models, request sessions, create/list/read (SQLite) |
| `/auth` | `oauth2_jwt.py` | OAuth2 password flow, JWT issue/verify, role guard |
| `/background` | `background_tasks.py` | `BackgroundTasks` — work after the response is sent |
| `/caching` | `caching.py` | In-memory TTL cache and thread-pool offloading |
| — | `tests/test_app.py` | `TestClient` — testing without a running server |

The timing header is seconds from middleware entry until `call_next` returns the
response. It can show the delay in `/middleware/slow`, but does not measure the
full transmission time of a streaming response or the client’s network latency.

## Try it

```bash
curl -X POST http://localhost:4005/auth/token -d "username=aria&password=password123"
curl "http://localhost:4005/db/books?after_id=0&limit=10"
curl -X POST "http://localhost:4005/background/signup?email=learner%40example.test"
curl http://localhost:4005/caching/data/foo
```

The SQLite list returns an array ordered by ascending book ID. Without
parameters it returns at most 50 books. Set `limit` from 1 to 100; pass
the last ID in a nonempty page as the next page's `after_id` (exclusive).
An empty array ends iteration. The list uses [SQLAlchemy's ORM select syntax](https://docs.sqlalchemy.org/en/20/orm/queryguide/select.html)
and keyset paging over the primary key,
not a snapshot: books added between requests can appear in later pages.

The cache lesson runs the simulated blocking data source in a thread pool, so a cache miss does not block unrelated requests. Freshness is measured with a monotonic clock: a value is cached for five seconds after computation finishes. Simultaneous misses for the same key share one computation; callers waiting for that computation receive `source: computed`, and later cache hits receive `source: cache`. Different keys can compute independently. Both the cache and in-flight registry are local to a worker, not shared across workers, and the completed-value cache keeps at most 128 entries. A fresh hit updates recency without extending its TTL. At capacity a new entry evicts the least recently used value; expired values are discarded when looked up or evicted. This limits completed entries, not bytes or pending fills.

The background-task lab sends no email. Use a synthetic address because the query string may appear in HTTP access logs. The example runs tasks in-process after sending the response; it does not persist jobs or retry failures. For work that must survive a restart, use a durable queue and an independently managed worker.

### Compare validation with a missing sample

In the [request-validation lab](app/topics/validation.py), open
`GET /validation/products/{product_id}` in Swagger UI. ID `1` returns the
sample. ID `0` returns 422 because the path value fails the [positive-integer
constraint](https://fastapi.tiangolo.com/tutorial/path-params-numeric-validations/).
ID `1001` passes validation but returns 404 because that sample does not
exist. For `POST /validation/products`, submit a positive price and
nonnegative quantity to receive the documented `created` envelope.
This lab echoes the validated body; it does not store products.

### Compare documented and actual errors

In Swagger UI, the [error-handling lesson](app/topics/error_handling.py)
shows the responses you can actually receive. Try these requests:

| Request | Status | JSON key | Extra header |
|---|---:|---|---|
| `GET /errors/http-exception` | 404 | `detail` | `X-Error-Type: not-found` |
| `GET /errors/custom-exception` | 409 | `error` | — |
| `GET /errors/validated/-1` | 400 | `detail` | — |
| `GET /errors/validated/not-a-number` | 422 | `detail` | — |

The first two routes intentionally never return 200. For the last route, an
integer below zero fails a route-level rule (400); a string that isn't an
integer fails FastAPI's input validation before that rule runs (422).
The [response declarations](https://fastapi.tiangolo.com/advanced/additional-responses/)
document these contracts; they do not automatically validate responses from
exception handlers. [Tests](tests/test_error_contracts.py) compare the
documented status, JSON shape, and header with actual HTTP responses.

## Continuous integration

GitHub Actions runs the test suite on Python 3.10, 3.11, and 3.12 for pushes to `master` and pull requests targeting `master`. Run the same check locally with `python -m pytest tests/ -v` after installing `requirements.txt` in a virtual environment.
