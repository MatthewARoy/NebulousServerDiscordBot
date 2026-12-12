# Configuration reference

All configuration is read from environment variables, typically via a `.env`
file in the project root. `nebulous_bot/config.py` is the source of truth — if
this document drifts, that file wins.

## Required

| Variable | Description |
|---|---|
| `DISCORD_TOKEN` | Bot token from the Discord Developer Portal. |
| `APPLICATION_ID` | Application ID from the Developer Portal (General Information). |
| `STEAM_API_KEY` | Steam Web API key. |

### Optional bootstrap: `SERVER_CONFIGS`

Pre-seed a list of guilds the bot should immediately know about — useful
when you (the maintainer) deploy the bot for a known set of servers. Any
guild *not* listed here can still set itself up at runtime via the
[`/setstatuschannel` admin command](COMMANDS.md#per-guild-setup-admin),
which writes to the database.

DB rows take precedence over env entries on `guild_id` collision, so a
guild admin can override the maintainer's bootstrap setting if they want.

If you don't need pre-seeded guilds, leave `SERVER_CONFIGS` unset. The bot
will start with no configured guilds and onboard each new join via
`/setstatuschannel`.

Format: a JSON array on a single line. Each entry maps one Discord server to:

- `guild_id` *(required)* — the Discord server ID.
- `status_channel_id` *(required)* — channel for the live-updating status embed.
- `notification_channel_id` *(optional)* — channel for player-threshold pings.
- `notification_role_id` *(optional)* — role to mention on threshold pings.

Single-server example:

```env
SERVER_CONFIGS=[{"guild_id": 1234567890, "status_channel_id": 9876543210}]
```

With threshold notifications:

```env
SERVER_CONFIGS=[{"guild_id": 1234567890, "status_channel_id": 9876543210, "notification_channel_id": 9876543210, "notification_role_id": 1122334455}]
```

Multiple guilds:

```env
SERVER_CONFIGS=[{"guild_id": 111, "status_channel_id": 222}, {"guild_id": 333, "status_channel_id": 444}]
```

## Optional

| Variable | Default | Description |
|---|---|---|
| `DISCORD_MESSAGE_CONTENT` | `true` | Legacy code fallback. Production and the example `.env` explicitly set `false`; keep it false and leave all privileged intents off. Recreate the container after an environment change. `--without-message-content` forces false locally. Startup logs the effective setting. |
| `UPDATE_INTERVAL` | `30` | Seconds between Steam server polls. |
| `STATUS_MESSAGE_REFRESH_INTERVAL` | `86400` | Seconds before posting a fresh status message (defaults to once per day). |
| `MAX_SERVERS_DISPLAY` | `20` | Maximum servers shown in the status embed. |
| `PLAYER_THRESHOLD` | `40` | Player count required to trigger a threshold notification. |
| `NOTIFICATION_INTERVAL` | `3600` | Minimum seconds between threshold notifications. |
| `DB_PATH` | unset | Override the SQLite path. Useful when mounting persistent storage (e.g. `/mnt/data/db.sqlite3` in production). |
| `DEPLOYMENT_TIME` | unset | ISO-8601 or Unix timestamp recorded as the deployment time, displayed by `/status`. Set this in the deploy script. |
| `TEST_COMMAND_BOT_IDS` | unset | Comma-separated puppet bot IDs allowed to run mention-prefixed smoke commands. Has no effect unless the guild allowlist also matches. |
| `TEST_COMMAND_GUILD_IDS` | unset | Comma-separated test guild IDs for the puppet harness and owner-triggered guild command sync. See [DISCORD_TEST_HARNESS.md](DISCORD_TEST_HARNESS.md). |

## `/ask` (optional)

`/ask` answers gameplay questions from the private `nebulous_ask` library. It is
off unless every item below is in place; otherwise the cog is not registered and
the bot logs why at startup. The library wheel and its corpus go in the
gitignored `vendor/` folder (built by the library's `scripts/vendor.py`); the
Dockerfile installs the wheel only when it is present. A new slash command only
appears in Discord after the owner runs the usual command sync.

The release image is built by CI from a clean checkout, so it contains neither
the wheel nor the corpus, and `deploy-to-oracle.sh` only ships that image.
`/ask` therefore cannot be turned on in production yet: setting `ASK_ENABLED`
there only logs that the library is not installed. Enabling it needs a way to
get the private wheel and corpus into the verified image.

| Variable | Default | Purpose |
|---|---|---|
| `ASK_ENABLED` | `false` | Master switch. |
| `ANTHROPIC_API_KEY` | unset | Claude API key. Use a key from a workspace with a monthly spend limit. |
| `ASK_GUILD_IDS` | unset | Guilds where `/ask` runs. Empty means no guilds (fails closed). |
| `ASK_CHANNEL_IDS` | unset | Optional channel allowlist inside those guilds. Empty means any channel. |
| `ASK_ALLOW_DMS` | `false` | Allow `/ask` in direct messages. |
| `ASK_MODEL` | library default (`claude-haiku-5-5`) | Claude model ID; set it to override the default. |
| `ASK_DAILY_BUDGET_USD` | `2.0` | Spend per UTC day after which `/ask` replies that the budget is used up. |
| `ASK_CORPUS_PATH` | `vendor/ask_corpus.sqlite` | Corpus file. |
| `ASK_LOG_PATH` | beside `DB_PATH` (else the project root) | Answer log: questions, answers, cost, feedback. |
| `ASK_LOG_RETENTION_DAYS` | `90` | Answer-log rows older than this are deleted daily. |

## Threshold notifications

To opt in to player-count pings:

1. Create a role in your Discord server (e.g. *Nebulous Notifications*).
2. Add `notification_channel_id` and `notification_role_id` to the matching
   `SERVER_CONFIGS` entry.
3. Members self-assign the role.

The bot pings the role at most once per `NOTIFICATION_INTERVAL`, even if
player count crosses the threshold multiple times.
