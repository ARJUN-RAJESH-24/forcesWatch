# ForcesWatch

> **Never miss an Indian Armed Forces officer-entry notification.**

A self-hosted, full-stack defence recruitment tracker that monitors official Indian military recruitment sources, detects new notifications, checks eligibility against your profile, and sends real-time alerts.

## What it tracks

| Force | Entries |
|---|---|
| Indian Army | CDS–IMA, SSC Tech, TGC, NCC Special Entry |
| Indian Navy | CDS–INA, SSC GS(X), SSC IT, SSC NAIC, SSC ATC, SSC Logistics, NCC Special Entry |
| Indian Air Force | CDS–AFA, AFCAT Flying, AFCAT GDT AE(L), AFCAT GDT AE(M), AFCAT GD Non-Tech ×6, GATE Score Entry, NCC Special Entry |
| CAPF | UPSC CAPF Assistant Commandant |
| Coast Guard | AC General Duty, AC Technical |
| Territorial Army | TA Commission |

## Architecture

```
Official Websites  →  Crawler (hourly, ETag/hash)  →  Change Detector
                                                               ↓
                                               Notification Parser + DB
                                                               ↓
                                               Eligibility Engine (per-field)
                                                               ↓
                                          Telegram Alert  +  React Dashboard
```

## Quick Start

### Prerequisites
- Docker Desktop

### 1. Copy environment config

```bash
cp .env.example .env
```

Edit `.env` with your Telegram bot token (optional) and any custom passwords.

### 2. Start everything

```bash
docker compose up
```

This will:
- Start PostgreSQL
- Run Alembic migrations
- Seed 30+ officer entries
- Start the FastAPI backend (port 8000)
- Start the Vite frontend (port 5173)
- Begin crawling official sources

### 3. Open the dashboard

http://localhost:5173

### 4. Configure your profile

Go to **Profile** and fill in your DOB, branch (CSE), percentage, CGPA, NCC status, GATE score.

The eligibility engine will automatically check every notification against your profile.

## Telegram Setup

1. Create a bot via [@BotFather](https://t.me/BotFather) — get the token
2. Send `/start` to [@userinfobot](https://t.me/userinfobot) — get your chat ID
3. Add both to `.env`:
   ```
   TELEGRAM_BOT_TOKEN=1234567890:ABCdef...
   TELEGRAM_CHAT_ID=987654321
   ```

## Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy async, APScheduler |
| Database | PostgreSQL 16 |
| Crawler | httpx, BeautifulSoup4, pdfplumber |
| Notifications | python-telegram-bot |
| Frontend | React 18, TypeScript, Tailwind CSS, TanStack Query |
| Container | Docker Compose |

## API

FastAPI auto-docs: http://localhost:8000/api/docs

Key endpoints:
- `GET /api/v1/notifications/` — all detected cycles
- `GET /api/v1/entries/?applicable_only=true` — entry universe
- `GET /api/v1/notifications/{id}/eligibility` — check your eligibility
- `POST /api/v1/sources/{source_id}/crawl` — trigger a manual crawl
- `PUT /api/v1/user/profile` — update your profile

## Crawl schedule

| Source | Interval |
|---|---|
| UPSC | Every 1 hour |
| Indian Army | Every 1 hour |
| Indian Navy | Every 1 hour |
| Indian Air Force | Every 1 hour |
| AFCAT Portal | Every 1 hour |
| Coast Guard | Every 2 hours |
| Territorial Army | Every 6 hours |
| Deadline checker | Every 30 minutes |

## Eligibility Engine

Each notification is checked against 9 fields:

| Field | Logic |
|---|---|
| Age | DOB window from notification, or typical age min/max |
| Degree | B.Tech, B.E., Graduation, etc. |
| Branch | Matched against accepted_branches list; "ANY" = always pass |
| Percentage/CGPA | Converts CGPA to approximate % if only CGPA is provided |
| Gender | Male/Female/All restriction |
| Final Year | Flagged as VERIFY if final year allowed and user is final-year |
| NCC | Certificate level (A/B/C) and wing (Army/Navy/Air) |
| GATE | Subject and optional minimum score |
| Employment | Territorial Army requirement |

Values: `true` ✓ / `false` ✗ / `"VERIFY"` ⚠ / `"N/A"` — 

## Project Structure

```
forcesWatch/
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── app/
│   │   ├── models/       # SQLAlchemy ORM
│   │   ├── api/          # FastAPI routers
│   │   ├── crawler/      # Per-source crawlers
│   │   ├── eligibility/  # Engine
│   │   ├── notifier/     # Telegram
│   │   ├── seed/         # Initial data (forces, sources, entries)
│   │   ├── main.py
│   │   └── scheduler.py
│   └── alembic/          # DB migrations
└── frontend/
    └── src/
        ├── components/   # Navbar, StatusPipeline, EligibilityBadge, etc.
        ├── pages/        # Dashboard, Entries, Notifications, Profile, Sources
        └── lib/          # API client, TypeScript types
```
