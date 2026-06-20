# Capture troubleshooting notes (session-derived)

## Symptoms observed
- `PIL.ImageGrab.grab(all_screens=True)` returned `OSError('screen grab failed')` while the machine was locked.
- RustDesk remote windows could be enumerated, but screenshots of those windows were black while the session was locked.
- After unlocking the screen, full desktop capture worked again.

## Practical lesson
- When desktop capture fails or turns black, check whether the local session is locked before changing alert logic.
- Do not assume the live page is broken; first verify the host desktop is visible and unlocked.
- In this workflow, the canonical split is:
  - **black / blank / unreadable / capture failed** -> short reminder in Feishu normal chat channel
  - **visible live warning overlay** -> Line webhook alert

## Preferred escalation text
- Feishu reminder: `黑屏了，截不到图。`
- Line warning alert: concise Chinese warning text that names the visible overlay/content.

## Verification hint
- Capture a fresh desktop screenshot after unlock and inspect whether the live windows show actual content before resuming confidence in monitoring.