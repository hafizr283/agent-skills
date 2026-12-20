---
name: "WhatsApp CLI (wacli)"
description: "CLI for WhatsApp messaging — sync history, search messages, send texts and files, manage contacts and groups. Use when an agent needs to send WhatsApp messages, search chat history, or manage WhatsApp groups."
---

# wacli — WhatsApp CLI

Sync, search, and send WhatsApp messages from the terminal. Built on `whatsmeow` (WhatsApp Web protocol).

- **Repo**: https://github.com/steipete/wacli
- **Author**: [@steipete](https://github.com/steipete)

## Installation

```bash
brew install steipete/tap/wacli
```

Or build from source:

```bash
go build -tags sqlite_fts5 -o ./dist/wacli ./cmd/wacli
```

## Authentication

```bash
# Shows QR code — scan with WhatsApp on your phone
wacli auth

# Start continuous sync (must be authenticated first)
wacli sync --follow

# One-shot sync: fetch latest messages + download media, then exit
wacli sync --once --download-media --idle-exit 5s
```

Default store directory: `~/.wacli` (override with `--store DIR`).

## Key Commands

### Send Messages

```bash
# Send a text message
wacli send text --to 1234567890 --message "hello"

# Send text to your own linked account ("Message Yourself")
wacli send text --to <self_jid> --message "update" --allow-self

# Send a file with caption
wacli send file --to 1234567890 --file ./photo.jpg --caption "Check this out"

# Send a file with custom display name
wacli send file --to 1234567890 --file /tmp/abc123 --filename report.pdf
```

**Message style:** Keep WhatsApp replies very short, direct, and casual (1–2 brief sentences matching the user's chat/Banglish tone — skip long explanations, filenames, or formal filler unless requested).

### Send Voice Notes (TTS → PTT)

When asked to send a short audio/voice note, generate natural speech with `edge-tts`, convert to OGG/Opus mono with `ffmpeg`, and send with `--ptt`:

1. Keep the script short (~15–30s), natural, and write tricky acronyms/extensions phonetically (e.g. `.wbpz` → `ডব্লিউ বি পি জেড`).
2. On Windows PowerShell 5.1, generate the MP3 via a UTF-8 Python script (`edge_tts.Communicate(text, voice)`) instead of passing Bengali Unicode on the CLI (avoids encoding corruption). Recommended Bengali male voice: `bn-BD-PradeepNeural`.
3. Convert and send as a native WhatsApp voice note:

```bash
ffmpeg -y -i reply.mp3 -c:a libopus -b:a 32k -ar 48000 -ac 1 reply.ogg
wacli send file --to <jid> --file reply.ogg --ptt --json
```

### Read & Search Messages

`chats`, `messages`, and `search` only read the local `~/.wacli` DB — always run `wacli sync --once --download-media --idle-exit 5s` first when checking for newly arrived messages/files.

```bash
# Find chat JID, then fetch newest messages (keep --limit small so truncation won't hide latest items)
wacli chats list --query "name" --json
wacli messages list --chat <jid> --limit 10 --json
wacli messages list --after YYYY-MM-DD --limit 20 --json

wacli messages search "meeting"
wacli messages search "project update" --json
```

`messages list` returns newest first; project key fields (`Timestamp`, `FromMe`, `Filename`, `LocalPath`, `Text`) instead of printing huge raw JSON. If `LocalPath` is empty on a media message, run `wacli media download --chat <jid> --id <MsgID>`.

### Groups

```bash
wacli groups list
wacli groups rename --jid 123456789@g.us --name "New Group Name"
```

### History Backfill

```bash
# Backfill older messages for a chat (requires primary device online)
wacli history backfill --chat 1234567890@s.whatsapp.net --requests 10 --count 50
```

### Media

```bash
wacli media download --chat 1234567890@s.whatsapp.net --id <message-id>
```

### Diagnostics

```bash
wacli doctor
```

## Output Modes

- Default: human-readable
- `--json`: structured JSON output for agents

## Environment Variables

- `WACLI_DEVICE_LABEL`: set linked device label shown in WhatsApp
- `WACLI_DEVICE_PLATFORM`: override linked device platform (defaults to `CHROME`)

## Rate Limit & Safe Usage

WhatsApp does not publish a fixed rate limit for linked-device accounts; anti-spam heuristics flag rapid bursts, identical repeated messages, and unsolicited messaging.

- **Keep one active session:** Run `wacli sync --follow` when sending multiple messages so `send` commands reuse the active connection instead of reconnecting each time. When a background `wacli sync --follow --lock-wait 60s` daemon is already running on Windows, `wacli send` succeeds directly without stopping it (never run `wacli sync --once` against a live `sync --follow` store lock; if a non-`--lock-wait` daemon blocks `send`, capture its `Win32_Process` `CommandLine`, stop it, sync/send with `--post-send-wait 5s`, and relaunch the exact daemon).
- **Pace automated sends:** Wait **10–30+ seconds** (with random jitter) between messages; avoid invoking `send` within a few seconds repeatedly.
- **Avoid repetitive blasts:** Do not send identical text repeatedly in a row; combine into a single message when possible.
- **Message known contacts only:** Avoid cold-messaging unknown numbers or bulk broadcasts to prevent blocks/restrictions.
- **Use local/read-only queries freely:** `messages search`, `messages list`, `chats list`, and `--read-only` read the local SQLite store (`~/.wacli`) with zero WhatsApp rate-limit risk.
