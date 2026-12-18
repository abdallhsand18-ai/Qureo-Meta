# Qureo Meta

Arabic Telegram bot for QUREO learning workflows, research PDF preparation, owner administration, AI staff tasks, and channel content management.

## Required environment variables

Set these in the hosting provider's **Secrets / Environment Variables** section. Do not commit real secrets.

- `BOT_TOKEN`: Telegram bot token from BotFather.
- `GEMINI_API_KEY`: General Gemini text key, used for research and the owner assistant.
- `BROWSER_USE_API_KEY`: Optional; ignored unless paid cloud browsing is explicitly enabled.
- `HYPERBROWSER_API_KEY`: Optional; ignored unless paid cloud browsing is explicitly enabled.
- `GEMINI_TASKS_API_KEY`: Optional dedicated text key for AI employee tasks. If empty, the bot falls back to `GEMINI_API_KEY`.
- `GEMINI_IMAGE_API_KEY`: Optional dedicated image-generation key. If empty, the bot falls back to `GEMINI_API_KEY`.

Optional settings:

- `GEMINI_MODEL`: text model for Gemini requests (default: `gemini-3.8-flash`).
- `GEMINI_IMAGE_MODEL`: image model (default: `gemini-nano-banana-3`).
- `CHANNEL_USERNAME`: public channel username (default: `@Qureo4`).
- `CHANNEL_URL`: public channel invite/link (default: `https://t.me/Qureo4`).
- `BOT_DB_PATH`: SQLite database path (default: `qureo_meta.sqlite3`).
- `BROWSER_PROVIDER`: Defaults to `local` (Playwright Chromium on the host).
- `ALLOW_PAID_CLOUD_BROWSERS`: Defaults to `0`; cloud browser sessions are forcibly disabled unless explicitly set to `1`.
- `BROWSER_USE_TIMEOUT_MINUTES`: Cloud session lifetime only, when paid cloud browsing is explicitly enabled.
- `HYPERBROWSER_ALLOW_LOCAL_FALLBACK`: Defaults to `1`; local Chromium is the no-cloud default.
- `HYPERBROWSER_REGION`: Browser execution region (default `europe-west`).
- `HYPERBROWSER_FALLBACK_REGIONS`: Optional comma-separated regions tried only after the first region fails to load platform JavaScript (default `us-east,us-west`). Each extra attempt creates a billable browser session.
- `HYPERBROWSER_USE_PROXY`: Defaults to `0`; enable only if the Hyperbrowser plan includes managed proxies.
- `HYPERBROWSER_PROXY_COUNTRY`: Optional ISO country code for the managed proxy, such as `EG`.

See `.env.example` for a template. Never paste API keys into GitHub files or Telegram messages.

## Telegram setup

1. Add the bot to the target channel.
2. Make it an administrator with permission to post messages and videos.
3. Set `CHANNEL_USERNAME` and `CHANNEL_URL` in the host if the channel is not Qureo4.
4. Keep one running bot instance per token when using long polling; duplicate instances can cause Telegram 409 conflicts.
5. The owner ID is configured in `bot.py` as `8010070815`.

## Owner features

Send `/admin` in a private chat with the bot. The owner control panel includes user/system statistics, error logs, QUREO diagnostics, research requests, AI staff, task history, an owner assistant, channel drafts, channel growth planning, image generation, broadcasts, service toggles, and admin permissions.

The image-generation button is owner-only. It uses `GEMINI_IMAGE_API_KEY` (or falls back to `GEMINI_API_KEY`) and `GEMINI_IMAGE_MODEL`. Image-model access, quotas, and billing depend on the Google AI Studio project attached to that key.

## AI staff

The staff buttons represent AI agents (not connected human employees). Each agent can be enabled/disabled and assigned a task; results and task status are saved in SQLite. The owner can also use automatic assignment, which chooses the enabled agent with the fewest previous tasks to balance the workload. Employee tasks use `GEMINI_TASKS_API_KEY` (or fall back to `GEMINI_API_KEY`).

## Channel growth and publishing

The channel assistant prepares draft posts and short video content. Publishing requires an explicit owner/admin approval button. Growth support provides organic content and engagement planning; it cannot guarantee or manufacture real followers, views, or engagement. Do not buy followers or use spam.

## Deployment

The repository is configured to run with local Playwright Chromium by default (no paid cloud browser session):

```bash
python bot.py
```

The Dockerfile installs Python dependencies and Playwright Chromium. QUREO/SPX sessions use local Chromium by default; Browser Use and Hyperbrowser keys are ignored unless `ALLOW_PAID_CLOUD_BROWSERS=1` is explicitly set. Configure `BOT_TOKEN` and `GEMINI_API_KEY` in the host. No cloud browser API key is required in no-cost mode. Keep the SQLite database on persistent storage if the host supports it; ephemeral disks can lose user/task history after redeploys.


## Lesson and practice solver

The session assistant exposes lesson navigation and a Gemini-powered practice solver for visible lesson activities. The solver reads the current page, maps visible multiple-choice, text, and dropdown controls, and uses only a clearly labelled check-answer button. It reports success only when the page exposes a positive result signal. It does not claim that a chapter is complete based only on filled answers. Exam, quiz, and assessment-like pages are excluded. Existing browser login, session handling, progress inspection, and lesson-file download features remain in place.

The actual QUREO and SPX page layouts can change. Verify the selectors and platform feedback against a real lesson page before relying on automated results; a missing or ambiguous control is reported as unverified rather than treated as success. The solver uses `GEMINI_TASKS_API_KEY` when configured and otherwise falls back to `GEMINI_API_KEY`. It applies answers only to visible controls and reports verified success only after a current, visible positive signal from the platform.
