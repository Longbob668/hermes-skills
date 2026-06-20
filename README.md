# TK-Live Hermes Skills

用于在另一台电脑的 Hermes Agent 复用 TK-Liver 直播间监控人格、技能说明和本地 watcher 示例。

## 仓库内容

```text
SOUL.md
skills/productivity/desktop-live-monitoring/
scripts/live_monitor_watcher.py
```

- `SOUL.md`：`tk-live` profile 的 TK-Liver 人格说明。
- `skills/productivity/desktop-live-monitoring/`：直播间桌面监控技能、规则、参考文档、验证脚本。
- `scripts/live_monitor_watcher.py`：本地截图、OCR、告警状态机 watcher 示例。

## 安装到另一台 Windows 电脑

在另一台电脑的 Git Bash 中执行：

```bash
git clone https://github.com/Longbob668/hermes-skills.git
cd hermes-skills

export PROFILE_HOME="$HOME/AppData/Local/hermes/profiles/tk-live"
mkdir -p "$PROFILE_HOME/skills"

cp SOUL.md "$PROFILE_HOME/SOUL.md"
cp -R skills/productivity "$PROFILE_HOME/skills/"
cp scripts/live_monitor_watcher.py "$PROFILE_HOME/live_monitor_watcher.py"
```

如果那台电脑还没有 `tk-live` profile，可先创建：

```bash
hermes profile create tk-live
```

## 配置 webhook

仓库中的 watcher 使用占位符：

```python
WEBHOOK_URL = 'PASTE_YOUR_LINE_OR_APPS_SCRIPT_WEBHOOK_HERE'
```

在新电脑上复用时，把它替换为本机要使用的真实 Line / Apps Script webhook：

```bash
python3 - <<'PY'
from pathlib import Path

p = Path.home() / 'AppData/Local/hermes/profiles/tk-live/live_monitor_watcher.py'
s = p.read_text(encoding='utf-8')
s = s.replace(
    "WEBHOOK_URL = 'PASTE_YOUR_LINE_OR_APPS_SCRIPT_WEBHOOK_HERE'",
    "WEBHOOK_URL = '你的真实 webhook 地址'",
)
p.write_text(s, encoding='utf-8')
PY
```

也可以直接告诉新电脑上的 Hermes：

> 把 `tk-live/live_monitor_watcher.py` 里的 `WEBHOOK_URL` 占位符替换成这个 webhook：xxxx

## 生效方式

修改 `SOUL.md`、技能或 profile 配置后，重启 Hermes gateway 或开启新 session：

```bash
hermes gateway restart
```

## 运行依赖提示

`live_monitor_watcher.py` 使用桌面截图和 OCR，目标电脑需要能访问真实桌面会话，并安装相关 Python 依赖，例如：

- `Pillow`
- `rapidocr_onnxruntime`

当前 watcher 默认路径面向 `tk-live` profile：

```python
~/AppData/Local/hermes/profiles/tk-live/live_monitor
```

## 不应提交的内容

本仓库不应提交本机私密配置和运行状态，例如：

- `.env`
- `auth.json`
- `config.yaml`
- `state.db*`
- `logs/`
- `sessions/`
- `cache/`
- `cron/output/`
- `live_monitor/latest.png`
- `live_monitor/state.json`
- `live_monitor/control.json`
- `live_monitor/watcher.log`
