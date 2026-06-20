# Missed-alert and control-chat false-positive lessons

## When the user reports a missed LIVE warning
- Treat the report as an incident, not a normal status question.
- Acknowledge the failure briefly and inspect current implementation/state before explaining.
- Check `state.json`, `last_capture_at`, `last_alert_at`, `watcher.log`, latest screenshot, and the active watcher process.
- Do not claim the alert path is fixed until the watcher code/config has been updated and verified with a deterministic test.

## Root causes observed in this session
- The previous watcher still used stale logic: normal cadence was effectively too slow and warning required all 3 cues instead of any 2 of 3.
- A live warning can be missed if it appears and disappears between captures; updated normal cadence is 3 minutes, warning/black retry cadence is 1 minute.
- The watcher can also misread the Feishu/Hermes control conversation as warning text if the desktop screenshot contains our own instructions.

## False-positive guard
- Warning cues must come from the monitored live-room screen, not from Feishu control chat, tool output, or monitoring instructions visible on the desktop.
- Do not treat Feishu/chat timestamps such as `23:41` as warning countdowns.
- Known warning countdowns are short popup timers like `04:44`.

## Verification pattern
- Run a syntax compile check on the watcher.
- Test the 2-of-3 cue logic with stub OCR text.
- Test that Feishu/Hermes control-chat text is ignored.
- Test that black/capture-failed only creates the Feishu flag after 3 consecutive failures.
- Restart the running watcher after code changes; otherwise the old process keeps old logic loaded.
