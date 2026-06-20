# Live monitoring false-positive + GMV reporting notes

## False-positive case observed
- Screenshot contained a normal live stream on the left and a GMV dashboard on the right.
- There was **no** LIVE warning / verification modal.
- A dark-theme / low-brightness heuristic alone can misclassify this as a warning because the dashboard and sidebar contain large dark regions.

## Fix
- Do not rely on darkness thresholds alone.
- Require a more modal-like center block: very dark center, low variance, and shape/coverage consistent with a blocking overlay.
- If the dashboard is split and one side is an analytics/GMV panel, treat dark panels as normal unless a blocking dialog is visible.

## GMV reporting requirement
- While `开始监控直播间` is active, run a separate 30-minute GMV report.
- Read GMV directly from the desktop screenshot dashboard.
- If 1 live room is active, report that room's GMV.
- If 2 live rooms are active, report them separately as `左边` and `右边`.
- Deliver the report in the current Feishu chat.
- When monitoring stops, GMV reporting stops too.

## Practical wording
- Warn only when the screenshot clearly shows a blocking warning overlay.
- Do not infer a warning from dark UI chrome, sidebars, or analytics cards.
