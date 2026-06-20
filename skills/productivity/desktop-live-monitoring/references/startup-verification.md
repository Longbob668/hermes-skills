# Startup Verification Notes

## What to verify after `开始监控直播间`
1. Both cron jobs are enabled:
   - `live-room-monitor`
   - `blackscreen-chat-alert`
2. The control bridge has `{"command":"start"}` in `live_monitor/control.json`.
3. The latest cron output for the main monitor is not a fresh failure.
4. The latest cron output for the blackscreen helper is not a fresh failure.
5. If capture errors repeat, inspect `live_monitor/watcher.log` before declaring the room black.

## Practical rule
- A start action is not complete until the jobs are enabled and at least one fresh scheduler run has been observed.
- A fresh `[SILENT]` response is acceptable for the blackscreen helper when no flag is present.
- Do not report success if the newest output is still an old cached run; check timestamps.
