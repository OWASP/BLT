# BLT-API

**Live Site:** [https://api.owaspblt.org/](https://api.owaspblt.org/)<br>
**Source Code:** [https://git.owaspblt.org/BLT/BLT-API](https://git.owaspblt.org/BLT/BLT-API)

<p align="center"><img src="logo.png" alt="blt-api logo" width="160" height="160"></p>

<p align="center">
  <strong>Full-featured REST API for OWASP BLT running on Cloudflare Workers</strong>
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#api-endpoints">API Endpoints</a> •
  <a href="#development">Development</a> •
  <a href="#deployment">Deployment</a>
</p>

<p align="center">
  <a href="https://deploy.workers.cloudflare.com/?url=https://git.owaspblt.org/BLT/BLT-API">
    <img src="https://deploy.workers.cloudflare.com/button" alt="Deploy to Cloudflare Workers" />
  </a>
</p>

---

## Overview

BLT-API is a high-performance, edge-deployed REST API that interfaces with all aspects of the [OWASP BLT (Bug Logging Tool)](https://git.owaspblt.org/BLT/BLT-Core) project. Built using Python on Cloudflare Workers, it provides efficient, globally-distributed access to BLT's bug bounty platform.

## Features

- 🚀 **Edge-deployed** - Runs on Cloudflare's global network for low latency
- 🐍 **Python-powered** - Built with Python for Cloudflare Workers
- �️ **D1 Database** - Uses Cloudflare D1 (SQLite) for data persistence
- �🔒 **Secure** - CORS enabled, authentication support
- 📊 **Full API Coverage** - Access to bugs, users, domains, organizations, projects, hunts, and more
- 📖 **Well-documented** - Comprehensive API documentation
- ⚡ **Fast** - Optimized for quick cold starts and efficient execution

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 18+
- [uv](https://github.com/astral-sh/uv) (Python package manager)
- [Wrangler](https://developers.cloudflare.com/workers/cli-wrangler/) (Cloudflare Workers CLI)

### Installation

```bash
# Clone the repository
git clone https://git.owaspblt.org/BLT.git
cd BLT-API

# Install dependencies
uv sync

# Install workers-py
uv tool install workers-py
```

## Beginner Friendly Setup 

Follow these steps to quickly set up and run the project locally in one place (combined from installation and local development sections):

### 1. Clone Repository
```bash
git clone https://git.owaspblt.org/BLT.git
cd BLT-API
```

### 2. Install Dependencies
```bash
uv sync
uv tool install workers-py
```
### 3. Setup Database
```bash
bash scripts/setup_local_db.sh
```

### 4. Run Development Server
```bash
wrangler dev --port 8787
```

### 5. Open in Browser

- Landing page: http://localhost:8787
- Interactive dashboard/docs: http://localhost:8787/dashboard

### Local Development

```bash
# Setup local database (automated script)
bash scripts/setup_local_db.sh

# Or manually:
wrangler d1 migrations apply blt-api --local
wrangler d1 execute blt-api --local --file=test_data.sql

# Start the development server
wrangler dev --port 8787

# The API will be available at http://localhost:8787
```

For detailed setup instructions, see [CONTRIBUTING.md](CONTRIBUTING.md).

### Running Tests

```bash
# Install test dependencies
uv sync --extra dev

# Run unit tests
uv run pytest

# Run specific test file
uv run pytest tests/test_router.py -v
```

**Note:** Integration tests for bugs endpoints are in development. You can test endpoints manually with the dev server running at `http://localhost:8788`.

## API Endpoints

### Health Check

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | BLT API landing page |
| GET | `/dashboard` | Interactive API dashboard and documentation |
| GET | `/health` | Health check endpoint |

Resource API endpoints are also available under the versioned `/v2` prefix (for example, `/v2/health` and `/v2/users`). Authentication APIs use the canonical `/api/auth/*` namespace.

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/auth` | Legacy browser entry that serves the API dashboard |
| POST | `/api/auth/signup` | Register a new user |
| POST | `/api/auth/signin` | Sign in and get Bearer JWT |
| GET | `/api/auth/verify-email` | Verify email address as JSON API |
| POST | `/api/auth/verify-local` | Localhost-only development verification |
| GET | `/api/auth/api-keys` | List user API keys, Bearer JWT required |
| POST | `/api/auth/api-keys` | Create a user API key, Bearer JWT required |
| DELETE | `/api/auth/api-keys/{id}` | Revoke a user API key, Bearer JWT required |

Legacy `/auth/*` and `/v2/auth/*` API paths are still accepted during the namespace migration, but new clients should use `/api/auth/*`.

### Bugs

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/bugs` | List all bugs (paginated) |
| GET | `/bugs/{id}` | Get a specific bug with screenshots and tags |
| POST | `/bugs` | Create a new bug |
| PATCH | `/bugs/{id}` | Update bug details (owner updates report content; staff updates privileged triage fields) |
| DELETE | `/bugs/{id}` | Delete a bug report |
| POST | `/bugs/{id}/upvote` | Upvote a bug (signed-in user, one per user) |
| DELETE | `/bugs/{id}/upvote` | Remove your upvote |
| POST | `/bugs/{id}/flag` | Flag a bug (signed-in user, one per user) |
| DELETE | `/bugs/{id}/flag` | Remove your flag |
| GET | `/bugs/search?q={query}` | Search bugs by URL or description |

#### List Bugs - `GET /bugs`

**Query Parameters:**
- `page` - Page number (default: 1)
- `per_page` - Items per page (default: 20, max: 100)
- `status` - Filter by status (e.g., `open`, `closed`, `reviewing`)
- `domain` - Filter by domain ID
- `verified` - Filter by verification status (`true` or `false`)

**Example Request:**
```bash
curl "http://localhost:8787/bugs?page=1&per_page=10&status=open&verified=true"
```

**Example Response:**
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "url": "https://example.com/page",
      "description": "SQL injection vulnerability",
      "status": "open",
      "verified": 1,
      "score": 85,
      "views": 125,
      "created": "2026-02-17 10:30:00",
      "modified": "2026-02-17 10:30:00",
      "is_hidden": 0,
      "rewarded": 50,
      "cve_id": "CVE-2024-12345",
      "cve_score": 8.5,
      "domain": 1,
      "domain_name": "Example Corp",
      "domain_url": "https://example.com"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 10,
    "count": 10,
    "total": 150,
    "total_pages": 15
  }
}
```

#### Get Single Bug - `GET /bugs/{id}`

Returns detailed bug information including screenshots and tags.

**Example Request:**
```bash
curl "http://localhost:8787/bugs/5"
```

**Example Response:**
```json
{
  "success": true,
  "data": {
    "id": 5,
    "url": "https://example.com/admin",
    "description": "Authentication bypass vulnerability",
    "markdown_description": "# Detailed Description\n\nFound auth bypass...",
    "label": "critical",
    "views": 245,
    "verified": 1,
    "score": 95,
    "status": "open",
    "user_agent": "Mozilla/5.0...",
    "ocr": null,
    "screenshot": "https://cdn.example.com/screenshot.png",
    "closed_date": null,
    "github_url": "https://github.com/example/repo/issues/123",
    "created": "2026-02-17 08:15:00",
    "modified": "2026-02-17 10:30:00",
    "is_hidden": 0,
    "rewarded": 100,
    "reporter_ip_address": null,
    "cve_id": "CVE-2024-67890",
    "cve_score": 9.1,
    "hunt": 3,
    "domain": 1,
    "user": 42,
    "closed_by": null,
    "domain_id": 1,
    "domain_name": "Example Corp",
    "domain_url": "https://example.com",
    "domain_logo": "https://cdn.example.com/logo.png",
    "upvotes": 12,
    "flags": 0,
    "screenshots": [
      {
        "id": 1,
        "image": "https://cdn.example.com/screenshot1.png",
        "created": "2026-02-17 08:20:00"
      },
      {
        "id": 2,
        "image": "https://cdn.example.com/screenshot2.png",
        "created": "2026-02-17 08:25:00"
      }
    ],
    "tags": [
      {"id": 1, "name": "authentication"},
      {"id": 2, "name": "critical"},
      {"id": 3, "name": "web"}
    ]
  }
}
```

#### Search Bugs - `GET /bugs/search`

Search for bugs by URL or description text.

**Query Parameters:**
- `q` - Search query (required)
- `limit` - Maximum results to return (default: 10, max: 100)

**Example Request:**
```bash
curl "http://localhost:8787/bugs/search?q=sql+injection&limit=20"
```

**Example Response:**
```json
{
  "success": true,
  "query": "sql injection",
  "data": [
    {
      "id": 15,
      "url": "https://example.com/search",
      "description": "SQL injection in search parameter",
      "status": "open",
      "verified": 1,
      "score": 80,
      "views": 89,
      "created": "2026-02-16 14:30:00",
      "modified": "2026-02-16 14:30:00",
      "is_hidden": 0,
      "rewarded": 0,
      "cve_id": null,
      "cve_score": null,
      "domain": 2,
      "domain_name": "Test Site",
      "domain_url": "https://test.example.com"
    }
  ]
}
```

#### Create Bug - `POST /bugs`

Create a new bug report.

**Required Fields:**
- `url` - URL where the bug was found (max 200 characters)
- `description` - Brief description of the bug

**Optional Fields:**
- `markdown_description` - Detailed markdown description
- `title` - Short title
- `severity` - Severity
- `bug_type` - Bug type
- `steps_to_reproduce` - Steps to reproduce
- `label` - Bug label/category
- `user_agent` - User agent string
- `ocr` - OCR text
- `screenshot` - Screenshot URL
- `github_url` - Related GitHub issue URL
- `hunt` - Hunt ID
- `domain` - Domain ID

Any other field is rejected with a 400. The server sets `verified`, `status`, `views`,
`rewarded`, `is_hidden`, the reporter and the reporter IP itself; `score`, `cve_id` and
`cve_score` are set by staff later through `PATCH /bugs/{id}`.

**Example Request:**
```bash
curl -X POST "http://localhost:8787/bugs" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/vulnerable-page",
    "description": "XSS vulnerability in comment field",
    "markdown_description": "# XSS Vulnerability\n\nFound reflected XSS...",
    "domain": 1
  }'
```

**Example Response:**
```json
{
  "success": true,
  "message": "Bug created successfully",
  "data": {
    "id": 156,
    "url": "https://example.com/vulnerable-page",
    "description": "XSS vulnerability in comment field",
    "status": "open",
    "verified": 0,
    "score": 0,
    "domain": 1,
    "user": 42,
    "created": "2026-02-18 09:15:00",
    "modified": "2026-02-18 09:15:00"
  }
}
```

Bugs endpoints use Cloudflare D1 database for direct queries. See [docs/DATABASE.md](docs/DATABASE.md) for schema details.

### Users

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/users` | List all users (paginated) |
| POST | `/users` | Create user account (rate-limited, validated, password-hashed) |
| GET | `/users/{id}` | Get a specific user |
| GET | `/users/{id}/profile` | Get user profile with statistics |
| GET | `/users/{id}/bugs` | Get bugs reported by user |
| GET | `/users/{id}/domains` | Get domains submitted by user |
| GET | `/users/{id}/followers` | Get users following this user |
| GET | `/users/{id}/following` | Get users this user follows |

### Domains

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/domains` | List all domains (paginated) |
| GET | `/domains/{id}` | Get a specific domain |
| GET | `/domains/{id}/tags` | Get tags for a domain |

Domain endpoints use Cloudflare D1 database. See [docs/DATABASE.md](docs/DATABASE.md) for details.

### Organizations

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/organizations` | List all organizations (paginated) |
| GET | `/organizations/{id}` | Get a specific organization |
| GET | `/organizations/{id}/domains` | Get organization domains |
| GET | `/organizations/{id}/bugs` | Get bugs from organization domains |
| GET | `/organizations/{id}/managers` | Get organization managers |
| GET | `/organizations/{id}/tags` | Get organization tags |
| GET | `/organizations/{id}/integrations` | Get organization integrations |
| GET | `/organizations/{id}/stats` | Get organization statistics |

### Projects

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/projects` | List all projects (paginated) |
| GET | `/projects/{id}` | Get a specific project |
| GET | `/projects/{id}/contributors` | Get project contributors |

### Bug Hunts

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/hunts` | List all bug hunts |
| GET | `/hunts/{id}` | Get a specific hunt |
| GET | `/hunts/active` | Get currently active hunts |
| GET | `/hunts/previous` | Get past hunts |
| GET | `/hunts/upcoming` | Get upcoming hunts |

### Statistics

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/stats` | Get platform statistics |
| GET | `/intelligence/trends` | Get public threat intelligence trends (`window`, `limit`) |

### Leaderboard

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/leaderboard` | Get global leaderboard |
| GET | `/leaderboard/monthly` | Get monthly leaderboard |
| GET | `/leaderboard/organizations` | Get organization leaderboard |

**Query Parameters for `/leaderboard/monthly`:**
- `month` - Month number (1-12)
- `year` - Year (e.g., 2024)

### Contributors

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/contributors` | List all contributors |
| GET | `/contributors/{id}` | Get a specific contributor |

### Repositories

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/repos` | List repositories |
| GET | `/repos/{id}` | Get a specific repository |

### Jobs

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/v2/jobs` | List owned jobs (paginated) |
| POST | `/v2/jobs` | Create a new job |
| GET | `/v2/jobs/{id}` | Get details of a job |
| PATCH | `/v2/jobs/{id}` | Update a job |
| POST | `/v2/jobs/{id}/view` | Record a view on a job |
| GET | `/v2/jobs/stats` | Get job post statistics |

### Hackathons

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/v2/hackathons` | List owned hackathons (paginated) |
| POST | `/v2/hackathons` | Create a new hackathon |
| GET | `/v2/hackathons/{slug}` | Get details of a hackathon by slug |
| PATCH | `/v2/hackathons/{id}` | Update a hackathon |
| POST | `/v2/hackathons/{id}/register` | Register a participant for a hackathon |

## Response Format

All API responses follow a consistent JSON format:

### Success Response

```json
{
  "success": true,
  "data": { ... },
  "pagination": {
    "page": 1,
    "per_page": 20,
    "count": 10,
    "total": 100
  }
}
```

### Error Response

```json
{
  "error": true,
  "message": "Error description",
  "status": 400
}
```

## Legacy API

{
    "issues": "https://legacy.owaspblt.org/api/v1/issues/",
    "userissues": "https://legacy.owaspblt.org/api/v1/userissues/",
    "profile": "https://legacy.owaspblt.org/api/v1/profile/",
    "domain": "https://legacy.owaspblt.org/api/v1/domain/",
    "timelogs": "https://legacy.owaspblt.org/api/v1/timelogs/",
    "activitylogs": "https://legacy.owaspblt.org/api/v1/activitylogs/",
    "organizations": "https://legacy.owaspblt.org/api/v1/organizations/",
    "jobs": "https://legacy.owaspblt.org/api/v1/jobs/",
    "security-incidents": "https://legacy.owaspblt.org/api/v1/security-incidents/"
}


## Database

This project uses Cloudflare D1 (SQLite) for data persistence. Some endpoints query the D1 database directly, while others proxy to the BLT backend API.

### D1-Integrated Endpoints

- `/domains` - Domain data stored in D1
- `/domains/{id}/tags` - Domain tags from D1
- `/bugs` - Bugs data stored in D1
- `/bugs/{id}` - Bug details with screenshots and tags from D1

### Database Operations

```bash
# Setup local database (recommended - uses script)
bash scripts/setup_local_db.sh

# Setup remote database
bash scripts/setup_remote_db.sh

# Or manually:
# Apply migrations locally
wrangler d1 migrations apply blt-api --local

# Load test data
wrangler d1 execute blt-api --local --file=test_data.sql

# Create new migration
wrangler d1 migrations create blt-api <description>

# Apply to production
wrangler d1 migrations apply blt-api --remote
```

For complete database guide including queries, schema, and patterns, see [docs/DATABASE.md](docs/DATABASE.md).

## Development

### Project Structure

```
BLT-API/
├── src/
│   ├── __init__.py         # Package initialization
│   ├── main.py             # Worker entry point
│   ├── router.py           # URL routing
│   ├── utils.py            # Utility functions
│   ├── client.py           # BLT backend HTTP client
│   ├── libs/               # Library modules
│   │   ├── __init__.py
│   │   ├── db.py           # Database helpers
│   │   ├── constant.py     # Constants and config
│   │   └── jwt_utils.py    # JWT authentication utilities
│   ├── handlers/           # Request handlers
│   │   ├── __init__.py
│   │   ├── auth.py         # Authentication (signup, signin, verify)
│   │   ├── bugs.py         # Bugs endpoints
│   │   ├── users.py        # Users endpoints
│   │   ├── domains.py      # Domains (D1-integrated)
│   │   ├── organizations.py
│   │   ├── projects.py
│   │   ├── hunts.py
│   │   ├── stats.py
│   │   ├── leaderboard.py
│   │   ├── contributors.py
│   │   ├── repos.py
│   │   ├── health.py
│   │   └── homepage.py     # Interactive API documentation
│   ├── services/           # Service modules
│   │   ├── __init__.py
│   │   ├── email_service.py      # Email sending (SendGrid)
│   │   ├── email_templates.py    # Email template renderer
│   │   └── templates/            # Email HTML templates
│   │       ├── base.html         # Base email template
│   │       ├── welcome.html      # Welcome email
│   │       ├── verification.html # Email verification
│   │       ├── password_reset.html
│   │       └── bug_confirmation.html
│   └── pages/              # Static pages
│       ├── index.html      # BLT API landing page template
│       └── dashboard.html  # Interactive API dashboard/docs template, served at /dashboard
├── scripts/                # Utility scripts
│   ├── migrate.sh          # Auto-migration script for deployments
│   ├── setup_local_db.sh   # Local database setup
│   └── setup_remote_db.sh  # Remote database setup
├── migrations/             # D1 database migrations
│   ├── 0001_init.sql
│   ├── 0002_add_bugs.sql
│   └── 0003_user_schema.sql
├── docs/                   # Documentation
│   └── DATABASE.md         # D1 database guide
├── tests/                  # Test files
├── test_data.sql           # Sample data for development
├── wrangler.toml           # Cloudflare Workers config
├── pyproject.toml          # Python project config
├── CONTRIBUTING.md         # Contribution guide
└── README.md
```

### Adding New Endpoints

1. Create a new handler in `src/handlers/`
2. Import and export it in `src/handlers/__init__.py`
3. Register the route in `src/main.py`

### Environment Variables

Configure these in `.env.sample` (copy to `.env` for local development) and set production values via Wrangler secrets.

| Variable | Description | Default |
|----------|-------------|---------|
| `BLT_API_BASE_URL` | BLT backend API URL | `https://api.owaspblt.org/v2` |
| `BLT_WEBSITE_URL` | BLT website URL | `https://owaspblt.org` |
| `BLT_API_KEY` | Optional legacy static API key accepted for compatibility | Optional |
| `JWT_SECRET` | Secret key for JWT tokens | Required |
| `USER_DATA_ENCRYPTION_KEY` | Key used to encrypt sensitive user fields | Required for encrypted user data |
| `USER_DATA_HASH_KEY` | Key used for user-data blind indexes (e.g., email hash) | Required for encrypted user data |
| `LOCAL_AUTH_OTP` | Localhost-only post-signup verification code that bypasses email delivery | Optional, defaults to `000000` |
| `SENDGRID_USERNAME` | Optional SendGrid username kept for service compatibility | Optional, defaults to `apikey` |
| `SENDGRID_API_KEY` | SendGrid API key used by the SendGrid Web API | Required for email |
| `SENDGRID_PASSWORD` | Backward-compatible alias for `SENDGRID_API_KEY` | Optional |
| `FROM_EMAIL` | Verified sender address for outgoing email | Required for email |

#### Email Service Setup (SendGrid)

The API uses SendGrid Web API v3 for sending emails (verification, password reset, etc.). Configure a verified sender and store the API key in `SENDGRID_API_KEY`. `SENDGRID_PASSWORD` is still accepted as a backward-compatible alias.

```toml
SENDGRID_USERNAME = "apikey"
SENDGRID_API_KEY = "SG.xxxxx"
FROM_EMAIL = "noreply@yourdomain.com"
```

**To set up SendGrid:**
1. Create or select a SendGrid API key with mail send permission.
2. Verify a sender identity or authenticated sending domain.
3. Set `SENDGRID_API_KEY` as a Wrangler secret, or `SENDGRID_PASSWORD` if you are using the legacy variable name.
4. Set `FROM_EMAIL` to the verified sender address.

For production, prefer a restricted API key with only mail send permission.

User signup sends a 24-hour email verification link through this service.

## Deployment

### Automatic Deployment with Migrations

The project is configured to automatically run D1 migrations before every deployment using Wrangler's build command. The migrations are defined in `wrangler.toml`:

```toml
[build]
command = "bash scripts/migrate.sh"
```

This means migrations will run automatically whenever you deploy, whether:
- Deploying manually with `wrangler deploy`
- Using Cloudflare's Git integration (automatic deploy on push)
- Running in CI/CD pipelines

### Deploy to Cloudflare Workers

```bash
# Login to Cloudflare (first time only)
wrangler login

# Deploy to production (migrations run automatically)
wrangler deploy

# Deploy to specific environment
wrangler deploy --env production
wrangler deploy --env development
```

### Cloudflare Git Integration (Recommended)

For automatic deployments when code is pushed to your repository:

1. Go to [Cloudflare Dashboard](https://dash.cloudflare.com) → **Workers & Pages**
2. Connect your GitHub/GitLab repository
3. Configure build settings:
   - **Build command**: Leave empty (build command is defined in `wrangler.toml`)
   - **Deploy command**: `wrangler deploy`
4. Every push to your main branch will automatically:
   - Run D1 migrations (via build command in `wrangler.toml`)
   - Deploy the updated worker

See [Cloudflare Git Integration docs](https://developers.cloudflare.com/workers/ci-cd/builds/git-integration/) for details.

### Manual Migration Control

If you need to run migrations separately:

```bash
# Apply migrations only
wrangler d1 migrations apply blt-api --remote

# Deploy without running build command (⚠️ WARNING: skips migrations!)
wrangler deploy --no-build
```

**Note:** Using `--no-build` will skip the migration step, which could lead to deploying code that expects schema changes that haven't been applied. Only use this if you've already run migrations separately.

## Authentication

BLT-API uses two credentials:

- JWT Bearer tokens for signed-in browser/UI sessions.
- User-owned API keys for programmatic access through `X-BLT-API-Key`.

Open `/` in a browser and use the auth modal to sign up, sign in, verify email links, and create user-owned `X-BLT-API-Key` values. The legacy `/auth` route serves the same homepage modal experience for existing email links.

For local development on `localhost`, create the account first. After the local signup request succeeds, the modal asks for the local verification code from `LOCAL_AUTH_OTP`, or `000000` when unset. This shortcut is rejected outside localhost and does not bypass production email verification.

Sign in:

```bash
curl \
  -H "Content-Type: application/json" \
  -d '{"identifier":"user@example.com","password":"YourPassword123!"}' \
  https://your-worker.workers.dev/api/auth/signin
```

Create a user-owned API key with the returned Bearer token:

```bash
curl \
  -H "Authorization: Bearer YOUR_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"local dev"}' \
  https://your-worker.workers.dev/api/auth/api-keys
```

Use that API key for programmatic requests:

```bash
curl \
  -H "X-BLT-API-Key: blt_live_xxxxx" \
  https://your-worker.workers.dev/bugs
```

The legacy static `BLT_API_KEY` remains accepted during migration, but new users should create account-owned API keys.

## Rate Limiting

The API follows Cloudflare Workers' execution limits:
- CPU time: 50ms (free), 30s (paid)
- Memory: 128MB
- Request size: 100MB

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for detailed setup instructions and development guidelines.

Quick start:
1. Fork the repository
2. Setup local environment (see CONTRIBUTING.md)
3. Create a feature branch
4. Make your changes
5. Test locally with `wrangler dev`
6. Submit a pull request

For database changes, see [docs/DATABASE.md](docs/DATABASE.md).

## Related Projects

- [OWASP BLT](https://git.owaspblt.org/BLT/BLT-Core) - Main BLT project
- [BLT Website](https://owaspblt.org) - Live BLT platform

## License

This project is licensed under the AGPL-3.0 License - see the [LICENSE](LICENSE) file for details

## Support

- 💬 [OWASP Slack](https://owasp.org/slack/invite) - Join #project-blt
- 🐛 [GitHub Issues](https://git.owaspblt.org/BLT/issues) - Report bugs
- 📖 [BLT Documentation](https://git.owaspblt.org/BLT/BLT-Core/blob/main/README.md)

---

<p align="center">
  Made with ❤️ by the OWASP BLT Community
</p>
