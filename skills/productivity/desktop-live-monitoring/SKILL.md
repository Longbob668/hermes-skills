---
name: desktop-live-monitoring
description: "Monitor the desktop for LIVE verification warnings using a local watcher, Feishu control input, and Line alerting."
version: 1.0.0
author: TK-Liver + Hermes Agent
license: MIT
platforms: [windows]
metadata:
  domain: monitoring
  tags: [desktop, screenshot, live-stream, tiktok, feishu, line, alerting, watcher, cron]
---

# Desktop Live Monitoring Workflow

## Purpose
Monitor the desktop with a stateful cadence: normal mode checks every 3 minutes, warning mode checks every 1 minute. If a screenshot shows a LIVE warning / verification overlay like the known examples, send a Line alert in Chinese:

> 出现警告画面了，内容是XXXX

Where `XXXX` is a concise summary of the warning text and visible state.

## Trigger Phrases
- **Start monitoring:** `开始监控直播间`
- **Stop monitoring:** `停止监控`
- **Status query:** `监控状态`

## What counts as a warning画面
Only treat the screenshot as a warning when visual OCR can confirm at least two of the following on the image itself:
1. “无活动” / “no activity” text is visible
2. “关闭直播警告” / “关闭直播” / live warning text is visible
3. A countdown timer is visible

If fewer than two cues are visible, do not alert.
- Any 2 of the 3 cues are enough to trigger a Line alert.
- Do not use darkness, blur, or general layout as a substitute for OCR/text evidence.
- Do not alert on a dark-themed normal live room or a GMV dashboard by itself.
- Do not alert on this Feishu/Hermes control conversation or visible tool-output text; warning cues must come from the monitored live-room screen, not from instructions shown in chat.
- See `references/capture-troubleshooting.md` for the lockscreen / RustDesk capture lessons from this session.
- See `references/capture-retry-and-routing.md` for the explicit retry-before-report rule and the Feishu-vs-Line channel split confirmed in this session.
See `references/live-warning-pattern.md` for the condensed visual checklist and alert wording examples.

## Workflow notes from this session
- Prefer a short Chinese alert in the exact form `出现警告画面了，内容是XXXX`.
- Include the countdown only if it is clearly visible.
- If the warning repeats with the same screen state, do not dedupe away the repeat alert while the warning persists; the user wants one notice per minute.
- A local background watcher is the right fit for capture; pair it with OCR/vision checks and keep heuristic darkness checks out of the alert path.
- Use Feishu for control input if available, and Line for alert output.
- When the user asks to start monitoring, implement the standard monitoring loop directly instead of asking which variant to use; only ask a question if the capture source itself is genuinely ambiguous.
- See `references/capture-troubleshooting.md` for the lockscreen / RustDesk capture lessons from this session.
- See `references/capture-retry-and-routing.md` for the explicit retry-before-report rule and the Feishu-vs-Line channel split confirmed in this session.

## Missed Alert Incident Response
When the user reports that a warning popup appeared but no alert was sent:
1. Treat it as an incident and acknowledge the failure briefly; do not defend the current setup before checking evidence.
2. Inspect `state.json`, `last_capture_at`, `last_alert_at`, latest screenshot, watcher process, and `watcher.log` around the reported time.
3. Check both missed-alert causes and false-positive causes: stale watcher code, wrong cadence, wrong 2-of-3 cue logic, old process still running, Feishu/Hermes control chat visible in the screenshot, and chat timestamps being misread as countdowns.
4. If code/config is changed, run deterministic verification for syntax, 2-of-3 cue detection, control-chat false-positive filtering, short-countdown parsing, and 3-consecutive black/capture-failed Feishu flag behavior.
5. Prefer the packaged verifier `scripts/verify_live_monitor_rules.py` after watcher edits; it checks the class-level invariants without sending webhooks or capturing the screen.
6. Restart the watcher after code changes and verify the new process is running before reporting completion.

## Capture failure handling
- Treat a single black screen, `screen grab failed`, or unreadable image as a transient screen/capture failure first.
- After the first black/capture-failed result, retry after **1 minute**.
- Retry up to **2 more times** before notifying the user.
- Only after **3 consecutive black/capture-failed results** should you send the short Feishu reminder.
- Keep the reminder text terse: `黑屏了，截不到图。`
- Do not change the warning alert path: visible warning overlays still go to Line.
- Implement this as an actual consecutive-failure counter (or equivalent state), not a one-off flag write.
- See `references/unexpected-silence-triage.md` for the popup-missed / no-alert debugging checklist.
- See `references/missed-alert-and-control-chat-false-positive.md` for the incident-response pattern when the user reports a missed alert, including control-chat false-positive prevention and verification steps.

- When the user asks to start monitoring, implement the standard monitoring loop directly instead of asking which variant to use; only ask a question if the capture source itself is genuinely ambiguous.
- See `references/capture-troubleshooting.md` for the lockscreen / RustDesk capture lessons from this session.
- See `references/live-warning-pattern.md` for the condensed visual checklist and alert wording examples.

## Operational Workflow
### Start
When the user says `开始监控直播间`:
1. Enable the monitoring loop.
2. Capture the desktop every 3 minutes in normal mode.
3. If a warning overlay is detected, immediately send the configured Line webhook alert and switch to 1-minute captures.
4. Send the warning to the configured Line webhook in the short Chinese form `出现警告画面了，内容是XXXX`.
5. Continue 1-minute captures while the warning persists.
6. When the warning disappears, switch back to 3-minute captures.
7. Continue until explicitly stopped.

### Stop
When the user says `停止监控`:
1. Stop the monitoring loop.
2. Cancel any scheduled jobs or background processes created for this task.
3. Clear any local alert flags used by helper jobs (for example blackscreen reminder flags), so no residual alerts continue after stop.
4. Confirm that monitoring has been stopped.

## Stop Checklist
When stopping this workflow, verify all of the following:
- the watcher/background process is killed
- all cron jobs created for the workflow are paused or removed
- any local reminder flag files are cleared
- no further alerts are being emitted after stop

## Pitfall from this session
A stop command can appear complete while one or more helper cron jobs are still active. Those residual jobs may continue sending reminders even after the watcher has been killed. Always inspect the job list and pause/remove every related job before telling the user the monitoring is fully stopped.

## Transport / Routing Rule
- The monitoring agent should send alerts directly to the Line webhook.
- Do not rely on cron job `deliver` routing as the alert path; cron can schedule the watcher, but the watcher owns alert delivery.
- If a control bridge exists, it should only write `control=start` / `control=stop` and not change the alert transport.

## Start Verification Checklist
- After starting monitoring, verify the helper jobs are actually enabled before telling the user it is running.
- Read the newest cron output file for the main monitor and the blackscreen helper; a fresh run with `[SILENT]` is normal, but a fresh `FAILED` run is not.
- If the control bridge is used, confirm `control.json` contains `{"command":"start"}` and the watcher clears it after consumption.
- If capture errors repeat, inspect `watcher.log` before assuming the room itself is black.
- When a user reports a popup without an alert, verify execution state first: `state.json` mode, `last_capture_at`, `last_alert_at`, latest screenshot, and `watcher.log` around the time window.
- Treat `[SILENT]` in cron output as “the cron job itself emitted nothing,” not as proof that the watcher never saw anything.
- See `references/startup-verification.md` for the exact verification sequence used in this session.
- See `references/unexpected-silence-triage.md` for the missed-alert / popup-between-captures checklist.

## GMV Reporting
- While monitoring is enabled, add a separate report job that runs every 30 minutes.
- The report should read the latest desktop screenshot and extract the live-room GMV shown on the dashboard.
- If only 1 live room is visible, report that single room's GMV.
- If 2 live rooms are visible, report them separately as left and right GMV.
- If monitoring is stopped, the GMV report job should stay silent.
- Deliver the report to the current Feishu chat in a short Chinese form.
- See `references/false-positive-and-gmv.md` for the monitoring split and GMV reporting requirement captured in this session.

## Cadence State Machine
- `normal` → capture every 3 minutes; if a warning is detected on that capture, send Line immediately and enter `warning`.
- `warning` → capture every 1 minute and send alerts every minute while the warning remains visible.
- `screen_failure` → after black screen / unreadable / capture failed, retry every 1 minute; only alert Feishu after 3 consecutive failures.
- Return to `normal` only after a fresh capture shows the warning overlay has disappeared.

## Alert Format
Send this exact style of alert:

`出现警告画面了，内容是XXXX`

`XXXX` should include:
- the live-ending countdown if visible
- whether verification is required
- a short note on the captcha/slider state
- any other critical visible change

## Implementation pointer
See `references/local-watcher-implementation.md` for the current state machine, payload shape, and cadence rules used in this session.
Use `scripts/verify_live_monitor_rules.py` as the deterministic post-edit verifier for watcher rule changes.

Example:
- `出现警告画面了，内容是直播检测到无活动，要求完成滑块验证，倒计时 04:44`

## Decision Rules
- If the screen is ambiguous, prefer notifying rather than staying silent.
- Do not invent missing text; if unreadable, say `内容不清晰`.
- If the warning disappears and the live preview returns to normal, do not send an alert.
- Do not spam duplicate alerts for the exact same screenshot state unless the countdown or message changes materially.
- A dark-themed live room or GMV dashboard is **not** a warning by itself.
- When the screenshot contains a split live view plus analytics/GMV panels, require a clearly blocking modal/overlay before alerting.
- If the visible state is “normal live stream + metrics dashboard”, classify it as normal unless explicit warning text or a modal is present.
- Do not treat the player/live duration timestamp shown at the bottom of the stream as the warning countdown; only the modal/overlay countdown counts.
- Do not treat Feishu/chat timestamps such as `23:41` as warning countdowns; warning countdowns in this workflow are short popup timers such as `04:44`.
- If the visible room is otherwise normal and only analytics panels are present, keep silence unless the overlay text itself is clearly warning text.
- See `references/live-warning-pattern.md` for the false-cue checklist and examples.

## Pitfalls
- The local watcher owns the cadence state machine; do not use a cron job's `deliver` setting as if it were the alert channel.
- If screenshot capture throws `screen grab failed`, first verify that the desktop session is unlocked and visible before blaming the webhook or OCR path.
- When the configured relay is an Apps Script URL, treat it as the outbound notification relay; the skill should not assume Hermes has a native Line channel configured.

## Suggested Implementation Pattern
Use a durable scheduled job or background watcher with a 3-minute interval.

### Data collection
- Capture the desktop screenshot.
- Analyze the screenshot with vision.
- Extract warning text and countdown if present.

### Delivery
- Send a short Feishu reminder only for black/blank/unreadable/capture-failed cases.
- Send warning overlays to the Line webhook.
- Keep every message short and actionable.

## Notes
- This skill describes the workflow and alerting policy.
- Actual screenshot capture and delivery depend on the currently available Hermes tools and configuration in this profile.