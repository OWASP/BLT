# Website Monitor

**Live Site:** [https://monitor.owaspblt.org/](https://monitor.owaspblt.org/)<br>
**Source Code:** [https://git.owaspblt.org/BLT/BLT-Monitor](https://git.owaspblt.org/BLT/BLT-Monitor)

A Cloudflare Python Worker website monitor. It checks website availability and
content every twenty minutes, stores recent history in Workers KV, and provides a
visual dashboard with a compact list view and detailed monitor pages.

## Features

- **Multi-Monitor Support**: Monitor multiple websites from a single dashboard
- **Compact List View**: Homepage shows all monitors at a glance with sparkline charts
- **Detailed Monitor Pages**: Click any monitor for comprehensive status information
- Monitors website availability every twenty minutes on a five-minute schedule driven by the [blt-cron](../blt-cron) dispatcher Worker
- Checks for specific keywords in website content
- Maintains the latest 30 checks in Workers KV for each monitor
- Visual dashboard with response time charts
- Downtime and recovery alerts to a forge chat channel (or Slack)
- Deployable on Cloudflare Python Workers with static assets
- Configurable websites and keywords via `monitors.json`

### OWASP welcome check

`lettuce_owasp_welcome` fetches `https://lettuce.owaspblt.org/health/welcome`, which answers
503 when the OWASP Slack welcome is failing and contains `welcome-healthy` only when it works
(see blt-lettuce's README, "OWASP welcome bot"). It ships with `"enabled": false` and is turned
on after the welcome cut-over.

### Alerts

Alerts go to the public `#blt-alerts` chat channel on git.owaspblt.org through the channel's
incoming webhook, stored as the `ALERT_WEBHOOK_URL` Worker secret. A message is posted only when a
monitor goes down or comes back, not on every failed check. A Slack incoming webhook in
`SLACK_WEBHOOK_URL` still works when `ALERT_WEBHOOK_URL` is unset. `POST /api/test-alert` (with the
API token) sends a test message.

## Dashboard Structure

- **Homepage (`public/index.html`)**: Displays a compact list of all monitors with inline sparkline charts
- **Monitor Detail Page (`public/monitor.html`)**: Shows comprehensive information for a specific monitor
- **Configuration (`public/monitors.json`)**: Defines the monitors to track

## Setup Instructions

1. **Clone or fork the [source code](https://git.owaspblt.org/BLT/BLT-Monitor)**

2. **Configure an alert webhook (optional)**:
   - On the forge, open the chat channel for alerts, add an incoming webhook and copy its URL
     (it is shown once). A Slack incoming webhook URL works too.

3. **Deploy the Cloudflare Python Worker**:
   - Install [uv](https://docs.astral.sh/uv/) and Node.js
   - Install the Python Worker development dependencies:
     ```bash
     uv sync
     ```
   - Authenticate with Cloudflare:
     ```bash
     npx wrangler login
     ```
   - Start the local development server:
     ```bash
     uv run pywrangler dev
     ```
   - Deploy the dashboard:
     ```bash
     uv run pywrangler deploy
     ```
   - Wrangler automatically provisions the `blt-monitor-history` KV namespace on the first
     deployment and adds its ID to `wrangler.toml`
   - The Worker serves the dashboard, exposes `/api/health`, and runs the
     monitor job every five minutes, checking one quarter of the monitors per run.
     A run writes its history back to KV only when a monitor's status changed or the
     newest stored check is an hour old, so steady monitors show hourly history.
     The schedule (`*/5 * * * *`) runs from the blt-cron dispatcher Worker, which
     calls `POST /__scheduled` with a shared secret; set the same value here:
     ```bash
     npx wrangler secret put CRON_SECRET
     ```
   - Optionally store the alert webhook as a Worker secret:
     ```bash
     npx wrangler secret put ALERT_WEBHOOK_URL
     ```
   - For Cloudflare Workers Builds connected to a git repository, clear the optional
     build command under **Settings > Build** and keep the deploy command as
     `npx wrangler deploy`. The included `npm run build` compatibility script
     is a no-op for existing build settings.
   - This Worker uses Cloudflare's built-in Python SDK through the
     `disable_python_external_sdk` compatibility flag, so Workers Builds can
     deploy it directly with Wrangler.

4. **Configure Monitors**:
   - Edit the `public/monitors.json` file
   - Add or modify monitor configurations:
     ```json
     [
       {
         "id": "owaspblt",
         "name": "OWASP BLT",
         "url": "https://owaspblt.org",
         "keyword": "OWASP",
         "enabled": true
       },
       {
         "id": "example",
         "name": "Example Site",
         "url": "https://example.com",
         "keyword": "Example",
         "enabled": false
       }
     ]
     ```
   - Each monitor requires:
     - `id`: Unique identifier (used in routes and KV keys)
     - `name`: Display name for the monitor
     - `url`: Website URL to monitor
     - `keyword`: Text to search for in the page content
     - `enabled`: Set to `false` to pause checks without removing the monitor

5. **Configure Manual Runs (Optional)**:
   - Create an ingest token and store it as a Worker secret:
     ```bash
     npx wrangler secret put INGEST_TOKEN
     ```
   - Invoke an immediate monitor run with:
     ```bash
     curl --request POST \
       --header "Authorization: Bearer <INGEST_TOKEN>" \
       https://<your-worker-domain>/api/run
     ```

## Usage

Once set up, the monitor will:
- Run automatically every twenty minutes for each configured monitor
- Store the latest 30 checks for each monitor in Workers KV
- Each monitor card shows:
  - Monitor name and URL
  - Current status (Up/Warning/Down)
  - Latest response time
  - Time since last check
  - Inline sparkline chart showing recent response times
- Click any monitor card to view detailed information
- Post an alert to #blt-alerts on the forge when a monitor goes down or comes back:
  - A website is down
  - A specified keyword is not found
- Maintain recent response time and keyword status history for each monitor

## Dashboard Features

### Homepage
The homepage (`index.html`) displays all monitors in a compact, easy-to-scan format:
- **Monitor Cards**: Each monitor appears as a clickable card
- **Status at a Glance**: Color-coded status badges (green=up, yellow=warning, red=down)
- **Sparkline Charts**: Small inline charts show response time trends
- **Quick Info**: See response time and last check time without clicking

### Monitor Detail Page
Click any monitor to see comprehensive information:
- Current configuration (website URL and keyword)
- Last check timestamp
- Current response time with min/max values
- Website status (up/down)
- Keyword status (found/not found)
- Full response time chart with recent history
- Recent checks table with detailed status
- Links to view source and raw JSON data

## Manual Testing

Use the authenticated `/api/run` endpoint shown in the setup instructions to
trigger an immediate monitor run.

## Troubleshooting

- If dashboard data is not updating, check the blt-cron Worker's logs and this
  Worker's logs in the Cloudflare dashboard, and that `CRON_SECRET` matches
- For alerts, check that the `ALERT_WEBHOOK_URL` Worker secret is set (`POST /api/test-alert`)
- Check that the target website allows automated monitoring
- Verify the keyword exists in the website content
- Check if the website's content is dynamically loaded (which might not be detected)
- Ensure the website URL is properly formatted (include https:// or http://)

## Contributing

Feel free to submit issues and enhancement requests!
