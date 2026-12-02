# 🚀 TaskFlow API

> A secure, async REST backend built with **FastAPI**, **PostgreSQL** and **SQLAlchemy 2.0**.
> Authentication done properly: Argon2 hashing, short-lived JWTs, and rotating refresh tokens with reuse detection.

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0_async-D71F00)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063)

<!-- Add a screenshot of your Swagger UI here:
![Swagger UI](docs/swagger.png)
-->

---

## ✨ Features

| | |
|---|---|
| 🔐 **Secure authentication** | Argon2id password hashing and short-lived JWT access tokens |
| 🔄 **Refresh token rotation** | Every refresh token is single-use. Replaying an old one revokes all of that user's sessions |
| 🗝️ **Hashed refresh tokens** | Only a SHA-256 hash is stored, so a database leak does not expose usable tokens |
| 👮 **Role-based access** | Regular users and superusers, enforced with reusable FastAPI dependencies |
| 🛡️ **Security middleware** | Request IDs, security headers, CORS and trusted-host protection |
| ✅ **Strict validation** | Pydantic v2 request and response schemas. Passwords and hashes never leave the API |
| 🗃️ **Async data layer** | SQLAlchemy 2.0 + asyncpg, UUID primary keys, Alembic migrations |
| 📄 **Self-documenting** | Interactive OpenAPI docs generated from the code |

---

## 🏗️ Architecture

```mermaid
flowchart TD
    Client([HTTP client]) --> MW[Middleware<br/>CORS · Trusted hosts · Security headers · Request ID]
    MW --> R[Routers<br/>auth · users · admin]
    R --> D[Dependencies<br/>token validation · role checks · DB session]
    R --> S[Services<br/>auth_service · user_service]
    S --> M[(PostgreSQL<br/>users · refresh_tokens)]
```

The code is split into layers so each part has one job:

| Layer | Responsibility |
|---|---|
| **Routers** | HTTP only: paths, status codes, translating errors into responses |
| **Schemas** | Validate what comes in and shape what goes out |
| **Services** | Business rules and database work. No HTTP knowledge |
| **Models** | Table definitions |
| **Core** | Configuration, database setup, security helpers, shared dependencies |

---

## 🔑 How authentication works

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API
    participant D as PostgreSQL

    C->>A: POST /auth/login (email, password)
    A->>D: Find user, verify Argon2 hash
    A->>D: Store SHA-256 hash of new refresh token
    A-->>C: Access token (15 min) + refresh token (7 days)

    C->>A: GET /users/me (Bearer access token)
    A-->>C: 200 profile

    C->>A: POST /auth/refresh (refresh token)
    A->>D: Revoke used token, store the new one
    A-->>C: New token pair

    Note over A,D: A revoked token coming back means possible theft,<br/>so all sessions of that user are revoked
```

---

## 🧰 Tech stack

| Area | Tools |
|---|---|
| Framework | FastAPI, Uvicorn (ASGI) |
| Database | PostgreSQL, SQLAlchemy 2.0 (async), asyncpg, Alembic |
| Validation and config | Pydantic v2, pydantic-settings |
| Security | argon2-cffi (Argon2id), PyJWT (HS256) |

---

## 📁 Project structure

```
taskflow-api/
├── alembic/              # Database migrations
├── alembic.ini
├── app/
│   ├── core/             # Config, database, security, dependencies, middleware
│   ├── models/           # SQLAlchemy models (User, RefreshToken)
│   ├── schemas/          # Pydantic request and response schemas
│   ├── services/         # Business logic
│   ├── routers/          # auth, users, admin endpoints
│   └── main.py           # App setup, middleware and router registration
├── tests/
├── .env.example
├── requirements.txt
└── README.md
```

---

## 🔌 API overview

Interactive docs are available at `/docs` when `DEBUG=true`.

| Method | Endpoint | Description | Access |
|---|---|---|---|
| `GET` | `/health` | Service status | Public |
| `GET` | `/health/db` | Database connectivity check | Public |
| `POST` | `/auth/register` | Create an account | Public |
| `POST` | `/auth/login` | Log in (OAuth2 form), returns access and refresh tokens | Public |
| `POST` | `/auth/refresh` | Exchange a refresh token for a new token pair | Public |
| `POST` | `/auth/logout` | Revoke a refresh token | Public |
| `GET` | `/users/me` | Current user's profile | Logged in |
| `GET` | `/users/{user_id}` | A user's profile | Self or superuser |
| `GET` | `/admin/users` | Paginated user list (`limit`, `offset`) | Superuser |

---

## ⚙️ Getting started

**Requirements:** Python 3.12+ and PostgreSQL 14+.

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure the environment
cp .env.example .env               # then edit the values (see below)

# 4. Create the database, then apply migrations
alembic upgrade head

# 5. Run the server
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000/docs> to try the API.

### Configuration

| Variable | Description | Default |
|---|---|---|
| `APP_NAME` | Application name shown in the docs | required |
| `DEBUG` | `true` enables `/docs`. `false` hides it and turns on HSTS | `false` |
| `DATABASE_URL` | e.g. `postgresql+asyncpg://user:password@localhost:5432/taskflow` | required |
| `SECRET_KEY` | Key used to sign JWTs | required |
| `ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `15` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime | `7` |
| `CORS_ORIGINS` | Allowed browser origins, as a JSON list | `[]` |
| `ALLOWED_HOSTS` | Accepted `Host` headers, as a JSON list | `["localhost", "127.0.0.1"]` |

Generate a strong secret key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

> Never commit your real `.env` file. Only `.env.example` belongs in the repository.

---

## 🧠 Design decisions

- **Argon2id over fast hashes.** Password hashing should be slow and memory-hard, so stolen hashes are expensive to crack.
- **Short access token, long refresh token.** A stolen access token expires quickly, and refresh tokens can be revoked.
- **Refresh tokens are stored hashed.** They are random, high-entropy strings, so SHA-256 is enough, and the database never holds a usable token.
- **Rotation with reuse detection.** Each refresh token works once. If a used token appears again, every session of that user is revoked.
- **UUID primary keys.** Identifiers cannot be guessed or counted by outsiders.
- **Thin routers, fat services.** Services raise domain exceptions and routers turn them into HTTP errors, which keeps the business logic reusable and easy to test.
- **Request IDs on every response.** Each request carries an `X-Request-ID`, so a single request can be traced through the logs.

---

## 🗺️ Roadmap

- [ ] Teams with per-team roles and permissions
- [ ] Tasks with filtering, search and pagination
- [ ] Email verification and password reset
- [ ] Google sign-in
- [ ] Rate limiting
- [ ] Automated tests, Docker and CI

---

## 👤 Author

**Raj Akhare** · [GitHub](https://github.com/Rajakhare) · [LinkedIn](https://linkedin.com/in/raj-akhare)