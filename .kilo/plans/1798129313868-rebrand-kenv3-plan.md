# Rebrand kenV1 to kenV3 in Bot Status & Branding

## Goal

Replace all user-facing and log-parsing occurrences of `kenV1 | envlogger` with `kenV3 | envlogger` so the bot's status, banners, embeds, filenames, and log lines reflect the new version name.

## Files to Modify

### 1. `bot.py` (primary source of user-facing strings)
- Replace every `kenV1 | envlogger` with `kenV3 | envlogger` across:
  - Log/print statements (`[kenV1 | envlogger] ...`)
  - Embed footers (`embed.set_footer(text="kenV1 | envlogger ...")`)
  - Generated header (`GENERATED_HEADER`)
  - Output filenames (`kenV1 | envlogger.txt`, `kenV1 | envlogger_bundle.zip`)
  - User-Agent strings
  - `NO_OUTPUT_NOTE` / `TRACE_SKIP_MESSAGE` comments if applicable

### 2. `keep_alive.py`
- `BANNER = "kenV1 | envlogger"` → `"kenV3 | envlogger"`

### 3. `server.ts`
- `const BANNER = 'kenV1 | envlogger'` → `'kenV3 | envlogger'`
- Log-parsing `clean.includes('[kenV1 | envlogger] ...')` patterns → `'[kenV3 | envlogger] ...'`
- `User-Agent: 'kenV1-supervisor'` → `'kenV3-supervisor'`
- `RUNTIME_BASE_DIR` path `kenv1_runtime` → `kenv3_runtime` (optional, internal)
- `kenv1_py_stage_` / `kenv1_py_` temp file prefixes → `kenv3_` (optional, internal)

### 4. `main.py`
- Log-parsing `"[kenV1 | envlogger] ..."` patterns → `"[kenV3 | envlogger] ..."`

### 5. `index.html`
- `<title>kenV1 | envlogger</title>` → `<title>kenV3 | envlogger</title>`
- `<meta property="og:title" content="kenV1 | envlogger" />` → `kenV3 | envlogger`

### 6. `metadata.json`
- `"name": "kenV1 | envlogger"` → `"kenV3 | envlogger"`

### 7. `bot.py` (internal log prefix consistency)
- All `[kenV1 | envlogger]` log prefixes → `[kenV3 | envlogger]`

## Implementation Notes

- Use a global find-and-replace of the literal string `kenV1 | envlogger` → `kenV3 | envlogger` across all source files. This covers the vast majority of occurrences (embeds, filenames, headers, log lines).
- Separately update internal identifiers (`kenv1_runtime`, `kenv1-bot`, `kenv1_supervisor`, `KENV1_*` env vars) only if desired — these are internal and don't affect user-facing status. Recommend keeping env var names unchanged for backward compatibility.
- The `GENERATED_HEADER` string changes output in generated Lua files; existing files are unaffected.

## Validation

1. Restart bot and verify health endpoint shows `bot_user` correctly.
2. Check Discord embed footers show `kenV3 | envlogger`.
3. Verify log lines in supervisor console use `[kenV3 | envlogger]` prefix.
4. Confirm output filenames are `kenV3 | envlogger.txt` / `kenV3 | envlogger_bundle.zip`.

## Out of Scope

- Renaming environment variables (`KENV1_*`) — kept for backward compatibility.
- Renaming systemd service files or setup.sh paths.
- Changing the Discord invite URL.