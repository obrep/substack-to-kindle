# Substack to Kindle

Sends Substack newsletters to your Kindle as EPUBs with generated cover images.

## How it works

1. Fetches emails from Gmail (direct Substack or forwarded)
2. Extracts article content from `div.body.markup`, discards all chrome
3. Downloads images, generates a cover (title + first image + author)
4. Converts to EPUB via Calibre, sends to Kindle
5. Optionally publishes the EPUBs as an OPDS feed for e-readers that pull over Wi-Fi (e.g. CrossPoint)

## Setup

### Prerequisites

1. **Gmail** with [App Password](https://myaccount.google.com/apppasswords) (2FA required)
2. **Kindle email** [whitelisted](https://www.amazon.com/gp/help/customer/display.html?nodeId=GX9XLEVV8G4DB28H) to accept from your Gmail

### Local development

```bash
brew install calibre
uv sync
cp .env.example .env  # fill in credentials
```

### Docker

```bash
docker compose up -d --build   # set PUID/PGID in .env to the owner of ./output
```

## Usage

```bash
# Poll for unseen emails forever, send to Kindle
uv run processor.py --daemon --kindle

# Poll without sending to Kindle (save EPUBs locally)
uv run processor.py --daemon

# Process unseen emails once, then exit
uv run processor.py --unseen --kindle

# Fetch last 3 emails
uv run processor.py -n 3

# Fetch emails since date
uv run processor.py --since 2025-01-01
```

**Flags:**
- `--daemon` — run forever, polling for unseen emails
- `--unseen` — one-shot, process only unseen emails
- `-n N` — limit to N most recent emails
- `--since DATE` — only emails after YYYY-MM-DD
- `--kindle` — send EPUBs to Kindle
- `--output-dir DIR` — EPUB output directory (default: ./epubs)

## Configuration (.env)

| Variable | Description |
|----------|-------------|
| `EMAIL_ADDRESS` | Gmail address |
| `EMAIL_PASSWORD` | Gmail [App Password](https://myaccount.google.com/apppasswords) |
| `KINDLE_EMAIL` | Your Kindle email |
| `CHECK_INTERVAL` | Seconds between checks (default: 300) |
| `FEED_PORT` | Daemon serves an OPDS feed on this port (default: 0 = off) |
| `FEED_TITLE` | Feed title (default: Newsletters) |
| `FEED_MAX_ENTRIES` | Newest N issues listed in the feed (default: 30) |
| `RETENTION_DAYS` | Delete EPUBs older than N days when the feed is on (default: 0 = keep) |
| `PUID` / `PGID` | Host user/group that owns `./output` (docker-compose only) |
| `LOOKBACK_DAYS` | Daemon re-checks emails from the last N days (default: 7) |
| `MAX_ATTEMPTS` | Conversion / Kindle-send attempts per email before giving up (default: 3) |
| `ALERT_EMAIL` | Failure alerts go here (default: `EMAIL_ADDRESS`) |

## State and filtering

- Progress is kept in `output/.state.json` (keyed by Message-ID), not in Gmail's read flag.
  Reading an issue in Gmail first doesn't stop it being processed; failed conversions and
  Kindle sends are retried up to `MAX_ATTEMPTS`, then you get an alert email; an issue that
  arrives both directly and forwarded is sent once. On the very first run, emails already
  marked read are recorded as handled (`legacy`), so nothing is re-sent.
- Direct Substack emails are kept only if `X-Mailgun-Tag: post` or a `List-Post` header is
  present (drops receipts, login codes, sign-in alerts). Forwarded emails fall back to subject rules.
- `python processor.py -n 5 --rebuild` regenerates the latest EPUBs without re-sending them.
- The feed server also answers `/health` (503 if the last successful poll is stale).

## Tests

```bash
uv run pytest
```

## OPDS feed (CrossPoint and other OPDS readers)

With `FEED_PORT` set, the daemon writes `opds.xml` next to the EPUBs in `--output-dir`
(Docker: `./output`) and serves that folder over plain HTTP, LAN-only, no auth:

- Feed: `http://<host>:<FEED_PORT>/opds` (also `/` and `/opds.xml`)
- Only `opds.xml` and `*.epub` are served; no directory listings
- Links are root-relative (`/name.epub`) because CrossPoint appends relative hrefs to the feed URL

On CrossPoint add it under Settings → OPDS servers (or in `/.crosspoint/opds.json`).
