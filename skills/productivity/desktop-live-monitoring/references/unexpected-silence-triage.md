# Unexpected silence / missed alert triage

Use this when the user says a warning popup appeared but no alert was sent.

## First check the execution evidence
1. Read `state.json`:
   - `enabled`
   - `mode`
   - `last_capture_at`
   - `last_alert_at`
2. Inspect the newest cron output for the monitor/helper jobs.
3. Check `watcher.log` around the user-reported time window.
4. Open the latest screenshot and verify what was actually visible.

## Interpret the result
- If the screenshot never shows at least 2 OCR cues, silence is correct.
- If the popup disappeared before the next capture, this is a cadence miss, not an OCR bug.
- If capture failed repeatedly, route to the blackscreen path.
- If `mode` stayed `normal`, the watcher was still using the 3-minute cadence.
- Do not treat `[SILENT]` cron output as proof that the watcher did nothing; it only means the cron wrapper had nothing to report.

## What to do next
- For short-lived popups, temporarily increase capture cadence so the next probe arrives sooner.
- If the user reports a visible popup and the system stayed silent, check whether the warning transition to 1-minute cadence happened too late or not at all.
- If the OCR text is present but not matching, inspect the exact visible phrases before changing the rule.
