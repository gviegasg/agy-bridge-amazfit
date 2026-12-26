---
name: agy-bridge
description: Request approval, send status updates, or pause/check the local AGY Bridge connected to the user's Amazfit (Zepp OS) smartwatch. Use when the user asks to confirm or approve actions on their watch, or before high-impact operations (deploys, migrations, destructive commands) when AGY Bridge is configured.
---

# AGY Bridge — Amazfit Smartwatch Approvals for Antigravity

Use this skill to request live confirmation from the user's **Amazfit (Zepp OS)** smartwatch via the local **AGY Bridge** server (`http://127.0.0.1:8765`).

## 1. Check availability

Before requesting watch approval, verify the local Bridge server is online:

```bash
agy-cli health
```

*(If `agy-cli` is not on `PATH`, run `python3 ~/.agy-bridge/app/server/cli.py health` or `python3 server/cli.py health` inside the project repo.)*

If unreachable, inform the user to start it with `agy-bridge --open` (or `systemctl --user start agy-bridge.service` on Linux).

## 2. Request approval on the watch

Keep `--detail` concise and the main title under **35 characters** so it reads cleanly on both square (GTS 4 / Active / Bip) and round (Balance / GTR 4 / T-Rex 3) displays:

```bash
# Standard approval
agy-cli ask "Run full test suite?" --detail "pytest + lint" --wait --timeout 180

# High-impact / critical approval (enforces 2-tap confirmation within 4s on the watch)
agy-cli ask "Deploy v1.4 to prod?" --detail "Release tag v1.4.0" --critical --wait --timeout 180
```

Always pass **`--critical`** for production deploys, database migrations, force pushes, or destructive file/data changes.

## 3. Interpret exit codes strictly

- **Exit code `0` (`confirmed`)**: The user tapped **Confirm** on the smartwatch — proceed with the action.
- **Exit code `2` (`cancelled`)**: The user tapped **Cancel** on the smartwatch — stop immediately and report the cancellation.
- **Exit code `3` (`expired`)**: The request timed out without a response — do **not** proceed automatically; ask the user in chat.

## 4. Helpful commands

```bash
agy-cli status               # Inspect current Bridge state and active pending approval
agy-cli notify-test          # Trigger a test push notification (ntfy / Telegram / Webhook)
agy-cli history --limit 10   # Review recent watch confirmations/cancellations
```
