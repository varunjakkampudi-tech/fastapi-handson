# Runtime flow

This is a single FastAPI teaching application, not a deployment template.
[The app factory](../app/main.py) registers one router per topic, a timing
middleware, and a custom handler that maps the example out-of-stock exception
to HTTP 409.

## Request path

```mermaid
flowchart TD
    Client["Client or Swagger UI"] --> Timer["ASGI middleware starts timing"]
    Timer --> Route["FastAPI matches route; resolves dependencies and validates inputs"]
    Route -->|Invalid input| Errors["HTTP 422 validation response"]
    Route -->|Valid input| Handler["Topic handler"]
    Handler --> DB["Book routes: per-request SQLAlchemy session"]
    Handler --> Cache["Cache route: process-local cache or shared fill"]
    Handler --> Other["Other topic handlers"]
    DB --> SQLite["Local SQLite file"]
    Cache --> Source["Miss: simulated source runs in worker thread"]
    DB --> Response["Response and X-Process-Time header"]
    Cache --> Response
    Other --> Response
    Errors --> Response
    Response --> Body["ASGI sends body, possibly in multiple chunks"]
```

- **Timing:** The header is set once when the middleware receives the downstream
  response, before the whole streaming body is sent. It excludes later chunks and
  cannot tell how long the client waited. See the [FastAPI middleware example](https://fastapi.tiangolo.com/tutorial/middleware/).
- **Database:** [Lifespan setup](../app/topics/database.py) creates the SQLite
  engine, ensures the schema is present, and attaches a session factory to this
  app instance. `Depends(get_db)` gives each book request its own session and
  closes it on release. The app removes its factory and disposes the engine at
  shutdown. A fresh import does not create or open `handson.db`.
- **Cache:** [The cache handler](../app/topics/caching.py) returns a fresh hit
  directly. On a miss it starts or joins one in-flight task for the key. The
  expiry clock starts after the fill completes. Hits update recency without
  extending freshness. At capacity, a new entry evicts the least recently used
  completed value. Canceling one waiter does not cancel the shared task.
- **Background:** [The signup example](../app/topics/background_tasks.py)
  returns a JSON acknowledgement and then runs two in-process tasks: a
  simulated welcome job and an audit log. It does not send an email or queue
  durable work.

## Check the running application

Start the app using the [README commands](../README.md#run-the-local-lab).
Open [Swagger UI](http://127.0.0.1:4005/docs) to inspect requests and responses,
or use these commands in a POSIX shell (on Windows, use the Swagger UI or
`curl.exe` with PowerShell-appropriate JSON quoting):

```bash
curl --fail-with-body -i http://127.0.0.1:4005/db/books
curl --fail-with-body -i -X POST http://127.0.0.1:4005/db/books \
  -H 'Content-Type: application/json' \
  --data '{"title":"Example book","author":"Example author"}'
```

The list returns HTTP 200 and a JSON array. The POST returns HTTP 200 with
`title`, `author`, and a generated `id`. Use a disposable working directory
if you do not want synthetic rows added to an existing local database. A fresh
database starts empty; an existing one does not.

Run `python -m pytest tests/ -q` after installing `requirements.txt` in a
virtual environment. The [database tests](../tests/test_database.py) assert
import safety, configured-path startup, success and not-found responses, and
persistence across app restarts. The test configuration uses temporary
SQLite files.

## Lab boundaries

The book example does not implement update or delete routes. Its local
SQLite setup is for practice and does not illustrate migration operations or
production database topology. Cache entries and pending fills do not share
state across workers. The completed-value cache caps entries, not bytes or
concurrent fills. A cached value may be evicted before its TTL expires.
The background task example has no durable queue or retry policy. Do not use real or sensitive
data in these labs.
