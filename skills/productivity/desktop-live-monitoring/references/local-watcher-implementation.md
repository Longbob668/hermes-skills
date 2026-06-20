# Local Watcher Implementation Notes

## State machine
- `normal`: capture every 3 minutes; if at least 2 of the 3 warning cues are visible, send Line immediately and enter `warning`.
- `warning`: capture every 1 minute and alert every minute while the warning persists.
- `screen_failure`: after black/unreadable/capture-failed result, retry every 1 minute; set the Feishu short-alert flag only after 3 consecutive failures.
- return to `normal` only after a fresh capture shows the warning overlay has disappeared.

## Files
- `state.json` — persistent watcher state
- `control.json` — incoming control commands
- `latest.png` — most recent screenshot
- `watcher.log` — runtime log

## Control protocol
Write one of these commands into `control.json`:
- `start` → enable monitoring
- `stop` → disable monitoring
- `status` → log current state

## Alert transport
- Send alerts directly to the configured Line webhook.
- Suggested payload shape:
  - `{"message":"出现警告画面了，内容是...","screenshot":"<path>"}`

## Operational pitfall
- Do not use cron `deliver` routing as the alert path; cron can launch or supervise the watcher, but the watcher should own alert delivery.
- Use a stateful local watcher for this class of task. A cron-style timer is fine for simple periodic checks, but once the cadence depends on whether the warning is visible, the watcher should own the state machine so it can switch intervals immediately and recover after restarts.
- When a user specifies the alert channel explicitly, treat that channel as the source of truth and align the watcher to it rather than introducing an intermediate platform route.