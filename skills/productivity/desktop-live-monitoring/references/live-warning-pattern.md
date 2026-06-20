# Live Warning Pattern Checklist

## Recognized warning shape
Trigger a Line warning when at least **2 of these 3 cues** are visible on the screenshot:
- “无活动” / “no activity”
- “关闭直播警告” / “关闭直播” / “直播警告” / live warning text
- a countdown timer

The shared screenshots had these traits:
- Centered dark semi-transparent modal overlay on top of a live preview
- Large countdown timer (e.g. `04:54`, `04:44`)
- Chinese/Thai-like message indicating no activity and asking to complete verification
- Slider captcha / puzzle-piece image verification
- Arrow slider control under the image
- Background livestream still faintly visible behind the modal

## Alert wording
Use a short alert in Chinese:
- `出现警告画面了，内容是直播检测到无活动，要求完成滑块验证，倒计时 04:44`

If the text is unreadable, use:
- `出现警告画面了，内容不清晰`

## Do not alert
Do not alert when the warning overlay is gone and the live preview returns to normal.

## Common false cues
- The large timestamp at the bottom of the live player is usually stream duration, not a warning countdown.
- Feishu/chat timestamps such as `23:41` are not warning countdowns; known warning countdowns are short popup timers such as `04:44`.
- Text visible in this Feishu/Hermes control conversation, tool outputs, or monitoring instructions must not trigger a Line warning.
- GMV / analytics side panels are companion dashboards, not warning signals by themselves.
- Do not infer a warning from dark UI chrome, panel layout, or the presence of the dashboard alone.
