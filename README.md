# Blog API

A REST API for blog posts and comments, built with FastAPI. Moderation, AI replies, search indexing
and emails run in the background, and a transactional outbox keeps those jobs from being lost when
Redis or Kafka is down.

## Features
- **Users**: registration with email verification, JWT access and refresh tokens, Argon2id password hashing.
- **Posts and comments**: create, read, update and delete, with pagination and filters by author and date.
  Limits: 200 characters for a title, 20,000 for a post and 2,000 for a comment.
- **AI moderation**: each new or edited post and comment is checked in the background and hidden if it is
  offensive. New content is visible until the check finishes. If the AI provider is down, the check is
  tried again for up to about 30 minutes; content that still could not be checked is hidden and checked
  again later. A hidden comment leaves a placeholder in the discussion of its post, without the text
  and the author. The comments of a hidden post are hidden with it.
- **AI auto-replies**: if the author turns them on, new posts get an AI-generated comment after a delay
  the author chooses (up to 24 hours).
  The API marks it with `is_auto_reply` until someone edits it.
- **Full-text search**: typo-tolerant search by words and word beginnings in post titles and content.
- **Analytics**: total and blocked comments per day.
- **Abuse protection**: per-IP rate limits on login, registration and resending the verification email.

## Architecture

Arrows show where data or commands go. Traefik runs only in production.

```mermaid
flowchart TB
    client([Client])
    traefik["Traefik<br/>(production only)"]
    api["FastAPI<br/>api"]
    beat["Celery beat<br/>celery-beat"]
    worker["Celery worker<br/>celery"]
    notify["Notification service<br/>notification-service"]
    pg[("PostgreSQL<br/>data + outbox_events")]
    es[("Elasticsearch<br/>posts index")]
    kafka[["Kafka"]]
    llm(["Groq / OpenAI API"])
    smtp(["SMTP server"])

    subgraph redis["Redis"]
        broker[("db 0<br/>Celery broker")]
        cache[("db 1<br/>cache + rate limits")]
    end

    client -->|HTTPS| traefik
    traefik -->|HTTP| api
    client -.->|"HTTP, development only"| api

    api -->|"data + outbox event,<br/>one transaction"| pg
    api -->|"posts pages, rate limits"| cache
    api -->|search| es
    api -->|"tasks, after commit"| broker
    api -->|"user events, after commit"| kafka

    beat -->|"run outbox relay every 5 s"| broker
    broker <-->|"run tasks,<br/>relay pending tasks"| worker

    worker -->|"read pending events, save results"| pg
    worker -->|"relay pending user events"| kafka
    worker -->|"index, update, delete posts"| es
    worker -->|"invalidate posts pages"| cache
    worker -->|"moderation, replies"| llm

    kafka -->|user events| notify
    notify -->|"read user, mark welcome email sent"| pg
    notify -->|emails| smtp
```

### Transactional outbox

1. The API saves the data and an `outbox_events` row in one PostgreSQL transaction, so an event exists
   only if its data does.
2. Right after the commit, the API tries to send the event: `celery:*` topics go to Celery through
   Redis, all others go to Kafka. Resent verification emails skip this step and wait for the relay.
3. If sending fails, the row stays pending. With Redis down a send gives up within about 3 seconds and
   does not hold up other requests. Every 5 seconds Celery beat starts a relay task that locks
   pending rows with `FOR UPDATE SKIP LOCKED` and sends them again.
4. Sent rows are deleted after 7 days.

Events are sent **at least once**, so a consumer can get the same event twice. A post gets only one
auto-reply because the task claims the post first, and a user already marked as welcomed gets no
second welcome email.

The outbox covers sending, not processing: only moderation tasks are retried when they fail, on
temporary AI provider errors (timeouts, rate limits and server errors). The notification service
tries each email up to 3 times on temporary SMTP errors, then logs the failure and moves on.

### Other flows

- **Moderation recheck**: posts and comments keep the time since when their text waits for a check. Every
  10 minutes Celery beat starts a task that checks up to 20 posts and 20 comments that have waited for more
  than an hour, oldest first. It stops at the first temporary AI provider error.
- **Search**: Elasticsearch returns matching post IDs, then the API loads the posts from PostgreSQL and
  leaves out blocked ones. If Elasticsearch is down, search returns 503.
- **Cache**: pages of the posts list are cached for 60 seconds. Creating, editing, deleting, blocking or
  unblocking a post makes all cached pages stale.
- **Startup**: the one-off `api_prestart` container waits for PostgreSQL, Kafka and Elasticsearch, creates
  the search index and template, and applies database migrations.

## Tech Stack
- **FastAPI** and **Pydantic**: the API, validation and serialization.
- **PostgreSQL** with **SQLAlchemy** (async) and **Alembic**: users, posts, comments and outbox events.
- **Celery** (worker and beat): moderation, auto-replies, search indexing and the outbox relay.
- **Redis**: Celery broker, posts list cache, rate limits and the resend cooldown.
- **Kafka**: user events for the notification service.
- **Elasticsearch**: full-text search in posts.
- **Traefik**: HTTPS, rate limiting and security headers in production.
- **Docker Compose**: runs the whole stack.
- **React**, **TypeScript** and **Vite**: the web pages in `frontend/`, on sample data for now.
- **pytest**, **Vitest**, **ruff** and **GitHub Actions**: tests, linting and CI.

## Getting Started

### Requirements
- Docker with Docker Compose v2
- make
- Python 3.12+ and Poetry, only to run tests and linting outside Docker

### Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/AndrewwSSS/Blog.git
   cd Blog
   ```

### Configuration

Create the .env file (it never overwrites an existing one):
```shell
make env
```

Fill in all required variables. Optional ones can stay empty to use their defaults.
Example values for local development:
```shell
   POSTGRES_USER=test
   POSTGRES_PASSWORD=test
   POSTGRES_DB=test
   POSTGRES_HOST=db

   SECRET_KEY=<output of: python -c "import secrets; print(secrets.token_urlsafe(32))">
   EMAIL_TOKEN_SALT=<another random string>

   KAFKA_URL=kafka:9092

   SMTP_USER=<your-smtp-login>
   SMTP_USER_PASSWORD=<your-smtp-app-password>

   GROQ_API_KEY=<your-groq-api-key>
```

Get a Groq key at https://console.groq.com/keys. Groq is the default for both moderation and
auto-replies. To moderate with OpenAI instead, set `CONTENT_VALIDATOR=openai` and `OPENAI_API_KEY`
(https://platform.openai.com/api-keys); auto-replies support only Groq.

### Running

```bash
make up         # start the stack in the background
make up-debug   # also start Flower (http://localhost:5555) and Kibana (http://localhost:5601)
make logs s=api # follow the logs of one service
make down       # stop everything (data volumes are kept)
```

Set `LOG_LEVEL` in `.env` to change how much the API logs (`INFO` by default). SQL parameters are never
logged, not even with `DEBUG`.

The interactive API docs are at http://localhost:8000/docs. All ports are bound to localhost only.

### Frontend

The web pages are in `frontend/` and need Node.js 24 or newer. They run on sample data and are not
connected to the API yet, so Docker is not needed:

```bash
cd frontend
npm install
npm run dev    # http://localhost:5173
npm test
npm run build  # check the types and build into frontend/dist
```

Log in as `tomas` with any password. The comment at the top of `frontend/src/api/sample.ts` lists how to
see the error and empty screens.

### Production (HTTPS with Traefik)

`docker-compose.prod.yaml` puts [Traefik](https://doc.traefik.io/traefik/) in front of the API:
it gets and renews a Let's Encrypt certificate, redirects HTTP to HTTPS, and adds a per-IP rate
limit, a 1 MiB request body limit and security headers. Only Traefik's ports 80 and 443 are
published; the API, database, Redis and Elasticsearch are reachable only inside the Docker
network. The services run the code built into the image (no source mounts, no `--reload`) and
restart automatically.

1. Point the DNS record of your domain to the server and open ports 80 and 443.
2. Set the domain in `.env`. `PUBLIC_BASE_URL` is used for the links in verification emails; without it
   they point to `http://127.0.0.1:8000`:
   ```shell
   DOMAIN=blog.example.com
   PUBLIC_BASE_URL=https://blog.example.com
   ```
3. Start it:

```bash
make up-prod    # start the stack behind Traefik
make down-prod  # stop it (data volumes and the certificate are kept)
```

Routes, limits and headers are in `traefik/dynamic.yml`. Traefik reads them from that file and has
no access to the Docker socket. Certificates are stored in the `traefik_acme` volume.

### Testing and linting

By default tests use SQLite and a fake Redis, so they need no running services, only a filled `.env`:

```bash
make install     # install dependencies with Poetry
make test-local  # run tests with Poetry
make lint        # check code with ruff
make format      # format code with ruff
```

Or run the tests inside the running API container:

```bash
make test
```

CI also checks the migrations and runs the tests on PostgreSQL. To do that locally, set
`TEST_DATABASE_URL` to a database whose name ends with `_test`: the tests drop all its tables.

Run `make` to see all commands.

## License

[MIT](LICENSE)
