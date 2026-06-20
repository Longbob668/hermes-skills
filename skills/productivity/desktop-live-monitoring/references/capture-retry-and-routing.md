# Capture retry and routing rule (session-derived)

## Confirmed user rule
- If a screenshot is black/unreadable or screenshot capture fails, retry after **1 minute**.
- Automatically retry **two more times** before notifying the user.
- Only after **3 consecutive black/capture-failed results total** should the system report it to the user.
- Do not interrupt the user on the first or second failure.

## Channel split
- **Black / blank / unreadable / capture failed** -> short reminder in the normal Feishu chat channel after 3 consecutive failures.
- **Visible warning overlay** -> Line webhook alert.

## Reminder text
- Feishu reminder should be short, e.g. `黑屏了，截不到图。`

## Operational note
- A single black/capture-failed result does not prove a persistent problem; it may be a transient desktop-session issue.
- When capture recovers before 3 consecutive failures, reset the failure counter and resume normal monitoring without reporting.