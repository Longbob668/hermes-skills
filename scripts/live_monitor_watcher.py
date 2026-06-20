import hashlib
import json
import os
import re
import time
from datetime import datetime
from urllib import request

from PIL import ImageGrab, ImageStat
from rapidocr_onnxruntime import RapidOCR

OCR = RapidOCR()

WEBHOOK_URL = 'PASTE_YOUR_LINE_OR_APPS_SCRIPT_WEBHOOK_HERE'
BASE = os.path.expanduser(r'~/AppData/Local/hermes/profiles/tk-live/live_monitor')
os.makedirs(BASE, exist_ok=True)
STATE_PATH = os.path.join(BASE, 'state.json')
CONTROL_PATH = os.path.join(BASE, 'control.json')
LATEST = os.path.join(BASE, 'latest.png')
LOG_PATH = os.path.join(BASE, 'watcher.log')
FEISHU_BLACKSCREEN_FLAG = os.path.join(BASE, 'feishu_blackscreen.flag')

NORMAL_INTERVAL = 180
WARNING_INTERVAL = 60
SCREEN_FAILURE_RETRY_INTERVAL = 60
POLL_EVERY = 5


def log(msg):
    line = f"[{datetime.now().isoformat(timespec='seconds')}] {msg}\n"
    with open(LOG_PATH, 'a', encoding='utf-8') as f:
        f.write(line)
    print(line, end='', flush=True)


def set_blackscreen_flag(message):
    payload = {'ts': datetime.now().isoformat(timespec='seconds'), 'message': message}
    with open(FEISHU_BLACKSCREEN_FLAG, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def clear_blackscreen_flag():
    try:
        if os.path.exists(FEISHU_BLACKSCREEN_FLAG):
            os.remove(FEISHU_BLACKSCREEN_FLAG)
    except Exception:
        pass


def default_state():
    return {
        'enabled': False,
        'mode': 'normal',
        'last_capture_at': '',
        'last_alert_at': '',
        'last_hash': '',
        'screen_failure_count': 0,
        'screen_failure_alerted': False,
        'last_screen_failure_at': '',
    }


def load_json(path, default):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_state():
    state = load_json(STATE_PATH, default_state())
    for key, value in default_state().items():
        state.setdefault(key, value)
    return state


# OCR-based warning rule: alert when at least 2 of these 3 cues are visible:
# 1) 无活动 / no activity,
# 2) 关闭直播警告 / 关闭直播 / 直播警告 / live warning text,
# 3) countdown timer.
def detect_warning(img):
    try:
        res, elapse = OCR(img)
    except Exception as e:
        return False, {'ocr_error': repr(e), 'cue_count': 0}

    items = []
    for item in res or []:
        try:
            text = str(item[1] or '').strip()
            score = float(item[2] or 0)
        except Exception:
            continue
        if text and score >= 0.45:
            items.append({'text': text, 'score': round(score, 3)})

    raw_text = ' '.join(x['text'] for x in items)
    compact = re.sub(r'\s+', '', raw_text).lower()

    # Ignore our own Feishu/Hermes control chat and tool-output text. A warning must come from
    # the monitored live-room screen, not from instructions visible in this conversation.
    false_context = any(k in compact for k in [
        'tk-liver直播监督员', 'hermes', 'read_file', 'patch:', '更新技能要求',
        '继续前面的工作', 'desktop-live-monitoring', 'cronjob', 'live_monitor_watcher',
    ])

    # Warning countdowns in the known popup are short countdown timers such as 04:44.
    # Do not treat Feishu/chat timestamps such as 23:41 as warning countdowns.
    countdown = None
    for match in re.finditer(r'\b\d{1,2}:\d{2}(?::\d{2})?\b', raw_text):
        token = match.group(0)
        try:
            first = int(token.split(':', 1)[0])
        except Exception:
            continue
        if first <= 9:
            countdown = match
            break

    has_no_activity = any(k in compact for k in ['无活动', '没有活动', 'noactivity', 'noactivitydetected', 'inactivity'])
    has_warning_text = any(k in compact for k in ['关闭直播警告', '关闭直播', '直播警告', 'livewarning', 'warning', '警告'])
    cue_count = sum([bool(has_no_activity), bool(has_warning_text), bool(countdown)])
    warning = (cue_count >= 2) and not false_context

    return warning, {
        'ocr_text': raw_text[:600],
        'ocr_count': len(items),
        'has_no_activity': has_no_activity,
        'has_warning_text': has_warning_text,
        'countdown': countdown.group(0) if countdown else '',
        'cue_count': cue_count,
        'false_context': false_context,
        'ocr_elapse': elapse,
    }


def detect_blackscreen(img):
    full = img.convert('L')
    stat = ImageStat.Stat(full)
    mean = stat.mean[0]
    var = stat.var[0]
    return (mean < 18 or var < 20), {'mean': round(mean, 1), 'var': round(var, 1)}


def send_webhook(message, screenshot_path=None):
    payload = {'message': message}
    if screenshot_path:
        payload['screenshot'] = screenshot_path
    data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    req = request.Request(WEBHOOK_URL, data=data, headers={'Content-Type': 'application/json'}, method='POST')
    with request.urlopen(req, timeout=30) as resp:
        return resp.status, resp.read().decode('utf-8', errors='ignore')


def reset_screen_failure(state):
    state['screen_failure_count'] = 0
    state['screen_failure_alerted'] = False
    state['last_screen_failure_at'] = ''
    clear_blackscreen_flag()


def record_screen_failure(state, now, reason, details=None):
    count = int(state.get('screen_failure_count') or 0) + 1
    state['screen_failure_count'] = count
    state['last_screen_failure_at'] = now
    payload = {
        'blackscreen': True,
        'ts': now,
        'reason': reason,
        'screen_failure_count': count,
    }
    if details is not None:
        payload['details'] = details

    # User rule: retry after 1 minute; alert Feishu only after 3 consecutive failures.
    if count >= 3 and not state.get('screen_failure_alerted'):
        set_blackscreen_flag('黑屏了，截不到图。')
        state['screen_failure_alerted'] = True
        payload['feishu_flag_set'] = True

    save_json(STATE_PATH, state)
    log(json.dumps(payload, ensure_ascii=False))


def capture_screen():
    try:
        return ImageGrab.grab(all_screens=True), 'ImageGrab'
    except Exception as e:
        raise OSError(f'screen grab failed: {e!r}')


def build_warning_message(metrics):
    parts = []
    if metrics.get('has_no_activity'):
        parts.append('检测到无活动')
    if metrics.get('has_warning_text'):
        parts.append('检测到直播警告/关闭直播提示')
    if metrics.get('countdown'):
        parts.append(f"倒计时 {metrics.get('countdown')}")
    return '出现警告画面了，内容是' + '，'.join(parts or ['疑似直播警告弹窗'])


def capture_and_check(state):
    try:
        img, method = capture_screen()
    except Exception as e:
        now = datetime.now().isoformat(timespec='seconds')
        state['last_capture_at'] = now
        record_screen_failure(state, now, 'capture_failed', {'error': repr(e)})
        return

    img.save(LATEST)
    warning, metrics = detect_warning(img)
    now = datetime.now().isoformat(timespec='seconds')
    state['last_capture_at'] = now

    if warning:
        state['mode'] = 'warning'
        reset_screen_failure(state)
        with open(LATEST, 'rb') as f:
            state['last_hash'] = hashlib.sha256(f.read()).hexdigest()
        message = build_warning_message(metrics)
        status, body = send_webhook(message, LATEST)
        state['last_alert_at'] = now
        save_json(STATE_PATH, state)
        log(json.dumps({
            'warning': True,
            'ts': now,
            'capture_method': method,
            'metrics': metrics,
            'webhook_status': status,
            'webhook_body': body[:300],
        }, ensure_ascii=False))
        return

    blackscreen, bmetrics = detect_blackscreen(img)
    if blackscreen:
        record_screen_failure(state, now, 'black_or_unreadable_screen', {'capture_method': method, 'metrics': bmetrics})
        return

    reset_screen_failure(state)
    if state.get('mode') == 'warning':
        log(json.dumps({'warning': False, 'ts': now, 'metrics': metrics, 'mode': 'normal'}, ensure_ascii=False))
    state['mode'] = 'normal'
    save_json(STATE_PATH, state)


def read_control():
    control = load_json(CONTROL_PATH, {})
    return control if isinstance(control, dict) else {}


def apply_control(state, control):
    cmd = (control.get('command') or '').strip()
    if not cmd:
        return state
    if cmd == 'start':
        if not state.get('enabled'):
            state['enabled'] = True
            log('control=start')
    elif cmd == 'stop':
        if state.get('enabled'):
            state['enabled'] = False
            reset_screen_failure(state)
            log('control=stop')
    elif cmd == 'status':
        log(json.dumps(state, ensure_ascii=False))
    control['command'] = ''
    save_json(CONTROL_PATH, control)
    save_json(STATE_PATH, state)
    return state


def next_interval(state):
    if int(state.get('screen_failure_count') or 0) > 0:
        return SCREEN_FAILURE_RETRY_INTERVAL
    if state.get('mode') == 'warning':
        return WARNING_INTERVAL
    return NORMAL_INTERVAL


def main():
    state = load_state()
    log('watcher started')
    while True:
        try:
            control = read_control()
            state = apply_control(state, control)
            if state.get('enabled'):
                interval = next_interval(state)
                last = state.get('last_capture_at')
                if last:
                    try:
                        last_dt = datetime.fromisoformat(last)
                        if (datetime.now() - last_dt).total_seconds() < interval:
                            time.sleep(POLL_EVERY)
                            continue
                    except Exception:
                        pass
                capture_and_check(state)
            time.sleep(POLL_EVERY)
        except Exception as e:
            log(f'error: {e!r}')
            time.sleep(10)


if __name__ == '__main__':
    main()
