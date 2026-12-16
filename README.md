# Qureo Meta

Arabic Telegram bot for QUREO learning workflows, research PDF preparation, owner administration, AI staff tasks, and channel content management.

## Required environment variables

Set these in the hosting provider's **Secrets / Environment Variables** section. Do not commit real secrets.

- `BOT_TOKEN`: Telegram bot token from BotFather.
- `GEMINI_API_KEY`: Google Gemini API key. Used for research, assistant, staff tasks, and image generation.

Optional settings:

- `GEMINI_MODEL`: text model for Gemini requests (default: `gemini-3.8-flash`).
- `GEMINI_IMAGE_MODEL`: image model (default: `gemini-3.1-flash-image`).
- `CHANNEL_USERNAME`: public channel username (default: `@Qureo4`).
- `CHANNEL_URL`: public channel invite/link (default: `https://t.me/Qureo4`).
- `BOT_DB_PATH`: SQLite database path (default: `qureo_meta.sqlite3`).

See `.env.example` for a template. Never paste API keys into GitHub files or Telegram messages.

## Telegram setup

1. Add the bot to the target channel.
2. Make it an administrator with permission to post messages and videos.
3. Set `CHANNEL_USERNAME` and `CHANNEL_URL` in the host if the channel is not Qureo4.
4. Keep one running bot instance per token when using long polling; duplicate instances can cause Telegram 409 conflicts.
5. The owner ID is configured in `bot.py` as `8010070815`.

## Owner features

Send `/admin` in a private chat with the bot. The owner control panel includes user/system statistics, error logs, QUREO diagnostics, research requests, AI staff, task history, an owner assistant, channel drafts, channel growth planning, image generation, broadcasts, service toggles, and admin permissions.

The image-generation button is owner-only. It uses `GEMINI_API_KEY` and `GEMINI_IMAGE_MODEL`. Image-model access, quotas, and billing depend on the Google AI Studio project attached to that key.

## AI staff

The staff buttons represent AI agents (not connected human employees). Each agent can be enabled/disabled and assigned a task; results and task status are saved in SQLite.

## Channel growth and publishing

The channel assistant prepares draft posts and short video content. Publishing requires an explicit owner/admin approval button. Growth support provides organic content and engagement planning; it cannot guarantee or manufacture real followers, views, or engagement. Do not buy followers or use spam.

## Deployment

The repository is configured to run with:

```bash
python bot.py
```

The Dockerfile installs the Python dependencies and Chrome for Playwright. Configure the required environment variables in the host before starting the service. Keep the SQLite database on persistent storage if the host supports it; ephemeral disks can lose user/task history after redeploys.
