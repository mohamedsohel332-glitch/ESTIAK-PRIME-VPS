"""
PRIME ESTIAK VPS MAX — Premium Multi-User Commercial VPS Hosting Panel
Owner: PRIME ESTIAK | Telegram: @primeestiak71 | Contact: 01748366035
"""
import os
import re
import sys
import time
import json
import shutil
import zipfile
import secrets
import threading
import subprocess
import urllib.request
from datetime import timedelta
from functools import wraps
from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, send_file, session, flash
)
from werkzeug.utils import secure_filename

try:
    import psutil
except ImportError:
    psutil = None

# =========================================================
# PATHS & PERSISTENT SECRET KEY (FIXES ADMIN LOGIN GLITCH)
# =========================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'user_files')
STATIC_FOLDER = os.path.join(BASE_DIR, 'static')

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(STATIC_FOLDER, exist_ok=True)

CONFIG_FILE = os.path.join(BASE_DIR, 'config.json')
DB_FILE = os.path.join(BASE_DIR, 'servers_db.json')
RESTART_PROTECTION_FILE = os.path.join(BASE_DIR, 'restart_protection.json')
USERS_FILE = os.path.join(DATA_DIR, 'users.json')
PRICING_FILE = os.path.join(DATA_DIR, 'pricing.json')
REDEEM_FILE = os.path.join(DATA_DIR, 'redeem_codes.json')
SECRET_KEY_FILE = os.path.join(DATA_DIR, '.secret_key')


def get_or_create_secret_key():
    env_key = os.environ.get('SECRET_KEY')
    if env_key and len(env_key) >= 16:
        return env_key
    if os.path.exists(SECRET_KEY_FILE):
        try:
            with open(SECRET_KEY_FILE, 'r', encoding='utf-8') as f:
                saved = f.read().strip()
                if len(saved) >= 16:
                    return saved
        except Exception:
            pass
    new_key = secrets.token_hex(32)
    try:
        with open(SECRET_KEY_FILE, 'w', encoding='utf-8') as f:
            f.write(new_key)
    except Exception:
        pass
    return new_key


app = Flask(__name__)
app.secret_key = get_or_create_secret_key()
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024  # 200MB max upload
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

DATA_LOCK = threading.RLock()
SERVER_LOCK = threading.RLock()
APP_START_TIME = time.time()
MAX_LOG_LINES = 150

DEFAULT_ICON = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='24' height='24' "
    "viewBox='0 0 24 24' fill='%2300ff00'%3E%3Cpath d='M20 9V7c0-1.1-.9-2-2-2h-4c0-1.1-.9-2-2-2H6"
    "c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2v-2h-2v2H6V5h4v2h8v2h2z'/%3E%3C/svg%3E"
)
PROFILE_IMAGE = "/static/profile.jpg"

DEFAULT_CONFIG = {
    "site_title": "PRIME ESTIAK VPS MAX",
    "site_header": "PRIME ESTIAK VPS MAX",
    "icon_url": DEFAULT_ICON,
    "profile_image": PROFILE_IMAGE,
    "owner_telegram": "@primeestiak71",
    "owner_phone": "01748366035",
    "theme": "matrix",
    "font_family": "default",
    "colors": {
        "matrix": {"name": "Matrix Green", "primary": "#00ff00", "secondary": "#00cc00", "accent": "#00ff80", "background": "#000000", "card_bg": "#0a0a0a", "text": "#00ff00", "danger": "#ff0000", "header_text": "#00ff00", "stats_text": "#00ff00"},
        "night": {"name": "Night Blue", "primary": "#4d88ff", "secondary": "#3366cc", "accent": "#aa88ff", "background": "#000000", "card_bg": "#0a0a0a", "text": "#4d88ff", "danger": "#ff4d4d", "header_text": "#4d88ff", "stats_text": "#4d88ff"},
        "ocean": {"name": "Ocean Blue", "primary": "#3399ff", "secondary": "#0066cc", "accent": "#ff99cc", "background": "#000000", "card_bg": "#0a0a0a", "text": "#3399ff", "danger": "#ff4d4d", "header_text": "#3399ff", "stats_text": "#3399ff"},
        "sunset": {"name": "Sunset Orange", "primary": "#ff9933", "secondary": "#cc6600", "accent": "#ff66b3", "background": "#000000", "card_bg": "#0a0a0a", "text": "#ff9933", "danger": "#ff4d4d", "header_text": "#ff9933", "stats_text": "#ff9933"},
        "blood": {"name": "Blood Red", "primary": "#ff4d4d", "secondary": "#cc0000", "accent": "#ff80bf", "background": "#000000", "card_bg": "#0a0a0a", "text": "#ff4d4d", "danger": "#ff0000", "header_text": "#ff4d4d", "stats_text": "#ff4d4d"},
        "neon": {"name": "Neon Purple", "primary": "#ff66ff", "secondary": "#cc33cc", "accent": "#ffff80", "background": "#000000", "card_bg": "#0a0a0a", "text": "#ff66ff", "danger": "#ff4d4d", "header_text": "#ff66ff", "stats_text": "#ff66ff"},
        "cyber": {"name": "Cyber Cyan", "primary": "#33ffff", "secondary": "#00cccc", "accent": "#ff80ff", "background": "#000000", "card_bg": "#0a0a0a", "text": "#33ffff", "danger": "#ff4d4d", "header_text": "#33ffff", "stats_text": "#33ffff"},
        "vapor": {"name": "Vapor Pink", "primary": "#ff99ff", "secondary": "#cc66cc", "accent": "#80ffff", "background": "#000000", "card_bg": "#0a0a0a", "text": "#ff99ff", "danger": "#ff4d4d", "header_text": "#ff99ff", "stats_text": "#ff99ff"},
        "gold": {"name": "Royal Gold", "primary": "#ffcc66", "secondary": "#cc9933", "accent": "#ffb380", "background": "#000000", "card_bg": "#0a0a0a", "text": "#ffcc66", "danger": "#ff4d4d", "header_text": "#ffcc66", "stats_text": "#ffcc66"},
        "silver": {"name": "Silver Grey", "primary": "#b3b3b3", "secondary": "#808080", "accent": "#cccccc", "background": "#000000", "card_bg": "#0a0a0a", "text": "#b3b3b3", "danger": "#ff4d4d", "header_text": "#b3b3b3", "stats_text": "#b3b3b3"},
        "crimson": {"name": "Crimson Red", "primary": "#dc143c", "secondary": "#8b0000", "accent": "#ff6b6b", "background": "#000000", "card_bg": "#0a0a0a", "text": "#dc143c", "danger": "#ff0000", "header_text": "#dc143c", "stats_text": "#dc143c"},
        "emerald": {"name": "Emerald Green", "primary": "#50c878", "secondary": "#2e8b57", "accent": "#98fb98", "background": "#000000", "card_bg": "#0a0a0a", "text": "#50c878", "danger": "#ff4d4d", "header_text": "#50c878", "stats_text": "#50c878"},
        "sapphire": {"name": "Sapphire Blue", "primary": "#0f52ba", "secondary": "#003366", "accent": "#6699ff", "background": "#000000", "card_bg": "#0a0a0a", "text": "#0f52ba", "danger": "#ff4d4d", "header_text": "#0f52ba", "stats_text": "#0f52ba"},
        "ruby": {"name": "Ruby Red", "primary": "#e0115f", "secondary": "#9b111e", "accent": "#ff69b4", "background": "#000000", "card_bg": "#0a0a0a", "text": "#e0115f", "danger": "#ff0000", "header_text": "#e0115f", "stats_text": "#e0115f"},
        "topaz": {"name": "Topaz Yellow", "primary": "#ffc87c", "secondary": "#e8a317", "accent": "#ffdb58", "background": "#000000", "card_bg": "#0a0a0a", "text": "#ffc87c", "danger": "#ff4d4d", "header_text": "#ffc87c", "stats_text": "#ffc87c"},
        "amethyst": {"name": "Amethyst Purple", "primary": "#9966cc", "secondary": "#6a0dad", "accent": "#d8b4fe", "background": "#000000", "card_bg": "#0a0a0a", "text": "#9966cc", "danger": "#ff4d4d", "header_text": "#9966cc", "stats_text": "#9966cc"},
        "jade": {"name": "Jade Green", "primary": "#00a86b", "secondary": "#006a4e", "accent": "#7ddfb3", "background": "#000000", "card_bg": "#0a0a0a", "text": "#00a86b", "danger": "#ff4d4d", "header_text": "#00a86b", "stats_text": "#00a86b"},
        "coral": {"name": "Coral Pink", "primary": "#ff7f50", "secondary": "#cd5c5c", "accent": "#ffa07a", "background": "#000000", "card_bg": "#0a0a0a", "text": "#ff7f50", "danger": "#ff4d4d", "header_text": "#ff7f50", "stats_text": "#ff7f50"},
        "indigo": {"name": "Indigo Blue", "primary": "#4b0082", "secondary": "#2c0066", "accent": "#8b5cf6", "background": "#000000", "card_bg": "#0a0a0a", "text": "#4b0082", "danger": "#ff4d4d", "header_text": "#4b0082", "stats_text": "#4b0082"},
        "rose": {"name": "Rose Gold", "primary": "#b76e79", "secondary": "#8a5a64", "accent": "#e8a2b0", "background": "#000000", "card_bg": "#0a0a0a", "text": "#b76e79", "danger": "#ff4d4d", "header_text": "#b76e79", "stats_text": "#b76e79"}
    },
    "fonts": {
        "default": "'Inter', 'Segoe UI', sans-serif",
        "hacker": "'Courier New', monospace",
        "terminal": "'Consolas', monospace",
        "code": "'JetBrains Mono', 'Fira Code', monospace",
        "retro": "'VT323', monospace"
    },
    "passwords": {
        "secret": "estiak69",
        "user": "PRIME_ESTIAK"
    }
}

DEFAULT_PRICING = {
    "currency": "৳",
    "currency_code": "BDT",
    "telegram": "@primeestiak71",
    "telegram_url": "https://t.me/primeestiak71",
    "phone": "01748366035",
    "bkash_number": "01748366035",
    "payment_note": "bKash Send Money করে ট্রানজেকশন আইডি সহ Telegram-এ মেসেজ দিন — সাথে সাথেই আপনার VPS অ্যাকাউন্ট বা রিডিম কোড পেয়ে যাবেন!",
    "plans": [
        {
            "id": "starter",
            "name": "Starter VPS",
            "duration": "24 Hours",
            "hours": 24,
            "price": "49",
            "max_servers": 1,
            "popular": False,
            "badge": "TRIAL",
            "features": "1 Active Server, Python / Node / Shell, 512MB RAM, Live Console Logs, Auto-Restart"
        },
        {
            "id": "basic",
            "name": "Basic VPS",
            "duration": "7 Days",
            "hours": 168,
            "price": "199",
            "max_servers": 3,
            "popular": False,
            "badge": "WEEKLY",
            "features": "3 Active Servers, Multi-File & ZIP Upload, pip & npm Installer, Telegram Bot 1-Click, 24/7 Keep-Alive"
        },
        {
            "id": "pro",
            "name": "Pro VPS",
            "duration": "30 Days",
            "hours": 720,
            "price": "499",
            "max_servers": 5,
            "popular": True,
            "badge": "MOST POPULAR",
            "features": "5 Active Servers, Full Code Editor & File Manager, Unlimited Modules, Auto-Restart Protection, Priority Support"
        },
        {
            "id": "ultra",
            "name": "Ultra Lifetime",
            "duration": "Lifetime",
            "hours": 0,
            "price": "1999",
            "max_servers": 15,
            "popular": False,
            "badge": "VIP LIFETIME",
            "features": "15 Active Servers, Lifetime Validity, Full VIP Controls, Dedicated Telegram Support, All Future Updates"
        }
    ]
}


def _read_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return json.loads(json.dumps(default))


def _write_json(path, data):
    with DATA_LOCK:
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, path)


def load_config():
    cfg = _read_json(CONFIG_FILE, DEFAULT_CONFIG)
    for k, v in DEFAULT_CONFIG.items():
        if k not in cfg:
            cfg[k] = v
    if 'passwords' not in cfg:
        cfg['passwords'] = DEFAULT_CONFIG['passwords'].copy()
    if 'secret' not in cfg['passwords'] or not cfg['passwords']['secret']:
        cfg['passwords']['secret'] = 'estiak69'
    if 'profile_image' not in cfg:
        cfg['profile_image'] = PROFILE_IMAGE
    return cfg


def save_config(cfg):
    _write_json(CONFIG_FILE, cfg)


def load_users():
    return _read_json(USERS_FILE, {})


def save_users(users):
    _write_json(USERS_FILE, users)


def load_pricing():
    p = _read_json(PRICING_FILE, DEFAULT_PRICING)
    for k, v in DEFAULT_PRICING.items():
        if k not in p:
            p[k] = v
    return p


def save_pricing(pricing):
    _write_json(PRICING_FILE, pricing)


def load_redeem_codes():
    return _read_json(REDEEM_FILE, {})


def save_redeem_codes(codes):
    _write_json(REDEEM_FILE, codes)


CONFIG = load_config()
if not os.path.exists(PRICING_FILE):
    save_pricing(DEFAULT_PRICING)
if not os.path.exists(USERS_FILE):
    save_users({})
if not os.path.exists(REDEEM_FILE):
    save_redeem_codes({})


def get_admin_password():
    env_pw = os.environ.get('ADMIN_PASSWORD')
    if env_pw:
        return env_pw
    return CONFIG.get('passwords', {}).get('secret', 'estiak69')


def get_theme_colors():
    return CONFIG.get('colors', {}).get(CONFIG.get('theme', 'matrix'), DEFAULT_CONFIG['colors']['matrix'])


# =========================================================
# RESTART PROTECTION
# =========================================================
def load_restart_protection():
    return _read_json(RESTART_PROTECTION_FILE, {"last_restart": 0, "restart_count": 0, "per_server": {}})


def save_restart_protection(data):
    try:
        _write_json(RESTART_PROTECTION_FILE, data)
    except Exception:
        pass


RESTART_DATA = load_restart_protection()


def can_restart(server_id=None, is_admin=False):
    global RESTART_DATA
    if is_admin:
        return True
    now = time.time()
    per_srv = RESTART_DATA.setdefault("per_server", {})
    key = server_id or "_global"
    rec = per_srv.get(key, {"window_start": 0, "count": 0})
    if now - rec.get("window_start", 0) > 1800:
        rec = {"window_start": now, "count": 1}
        per_srv[key] = rec
        RESTART_DATA["last_restart"] = now
        save_restart_protection(RESTART_DATA)
        return True
    if rec.get("count", 0) < 5:
        rec["count"] = rec.get("count", 0) + 1
        per_srv[key] = rec
        RESTART_DATA["last_restart"] = now
        save_restart_protection(RESTART_DATA)
        return True
    return False


# =========================================================
# SERVER STORAGE & PROCESS MANAGEMENT
# =========================================================
SERVERS = {}


def append_log(server_id, line):
    with SERVER_LOCK:
        server = SERVERS.get(server_id)
        if not server:
            return
        logs = server.get('logs', [])
        logs.append(f"[{time.strftime('%H:%M:%S')}] {line}")
        if len(logs) > MAX_LOG_LINES:
            logs = logs[-MAX_LOG_LINES:]
        server['logs'] = logs


def get_recent_logs(server_id):
    with SERVER_LOCK:
        server = SERVERS.get(server_id)
        if not server:
            return []
        return list(server.get('logs', [])[-MAX_LOG_LINES:])


def save_servers():
    with SERVER_LOCK:
        data = {}
        for sid, s in SERVERS.items():
            data[sid] = {
                'display_name': s.get('display_name', sid),
                'cmd': s.get('cmd', ''),
                'cwd': s.get('cwd', ''),
                'path': s.get('path', ''),
                'auto_restart': s.get('auto_restart', False),
                'restart_interval': s.get('restart_interval', '1h'),
                'status': s.get('status', 'stopped'),
                'intentional_stop': s.get('intentional_stop', True),
                'last_start_time': s.get('last_start_time', 0),
                'owner': s.get('owner', 'admin'),
                'logs': s.get('logs', [])[-MAX_LOG_LINES:]
            }
    try:
        _write_json(DB_FILE, data)
    except Exception:
        pass


def load_servers():
    global SERVERS
    saved = _read_json(DB_FILE, {})
    with SERVER_LOCK:
        for sid, s in saved.items():
            SERVERS[sid] = {
                'process': None,
                'display_name': s.get('display_name', sid),
                'cmd': s.get('cmd', ''),
                'cwd': s.get('cwd', ''),
                'auto_restart': s.get('auto_restart', False),
                'restart_interval': s.get('restart_interval', '1h'),
                'logs': s.get('logs', ["Restored from previous session..."])[-MAX_LOG_LINES:],
                'status': 'stopped',
                'intentional_stop': s.get('intentional_stop', True),
                'path': s.get('path', ''),
                'last_start_time': s.get('last_start_time', 0),
                'owner': s.get('owner', 'admin')
            }


load_servers()


def get_system_stats():
    if psutil is None:
        return 0.0, 0.0
    try:
        cpu = psutil.cpu_percent(interval=0.1)
        ram = psutil.virtual_memory().percent
        return round(cpu, 1), round(ram, 1)
    except Exception:
        return 0.0, 0.0


def kill_process_completely(proc):
    if proc is None:
        return
    try:
        if psutil is not None:
            try:
                parent = psutil.Process(proc.pid)
                children = parent.children(recursive=True)
                for child in children:
                    try:
                        child.terminate()
                    except Exception:
                        pass
                _, alive = psutil.wait_procs(children, timeout=2)
                for child in alive:
                    try:
                        child.kill()
                    except Exception:
                        pass
                parent.terminate()
                try:
                    parent.wait(timeout=2)
                except Exception:
                    parent.kill()
                return
            except Exception:
                pass
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except Exception:
            proc.kill()
    except Exception:
        pass


def log_monitor(server_id, proc_obj):
    try:
        for line in iter(proc_obj.stdout.readline, ''):
            with SERVER_LOCK:
                if server_id not in SERVERS or SERVERS[server_id].get('process') != proc_obj:
                    break
            if line:
                append_log(server_id, line.rstrip())
    except Exception:
        pass
    finally:
        try:
            proc_obj.stdout.close()
        except Exception:
            pass
    exit_code = proc_obj.poll()
    with SERVER_LOCK:
        if server_id in SERVERS and SERVERS[server_id].get('process') == proc_obj:
            SERVERS[server_id]['status'] = 'stopped'
            SERVERS[server_id]['process'] = None
            append_log(server_id, f"⚪ Process exited (code {exit_code})")
    save_servers()


def start_server_internal(server_id, server):
    with SERVER_LOCK:
        proc = server.get('process')
        if server.get('status') == 'running' and proc and proc.poll() is None:
            return True
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    work_dir = os.path.join(server['path'], server.get('cwd', ''))
    if not os.path.exists(work_dir):
        work_dir = server['path']
    try:
        if not server.get('cmd') or not server['cmd'].strip():
            append_log(server_id, "❌ Error: No start command specified")
            return False
        if not os.path.exists(work_dir):
            os.makedirs(work_dir, exist_ok=True)
        proc = subprocess.Popen(
            server['cmd'],
            shell=True,
            cwd=work_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.PIPE,
            text=True,
            bufsize=1,
            universal_newlines=True,
            env=env,
            preexec_fn=os.setsid if os.name != 'nt' else None
        )
        with SERVER_LOCK:
            server['process'] = proc
            server['status'] = 'running'
            server['intentional_stop'] = False
            server['last_start_time'] = time.time()
        append_log(server_id, f"🚀 Server started: {server['cmd']}")
        threading.Thread(target=log_monitor, args=(server_id, proc), daemon=True).start()
        save_servers()
        return True
    except Exception as e:
        append_log(server_id, f"❌ Failed to start: {str(e)}")
        return False


def stop_server_internal(server_id, reason="Stopped"):
    with SERVER_LOCK:
        server = SERVERS.get(server_id)
        if not server:
            return False
        proc = server.get('process')
        server['process'] = None
        server['status'] = 'stopped'
        server['intentional_stop'] = True
    if proc:
        kill_process_completely(proc)
    append_log(server_id, f"⏹️ {reason}")
    save_servers()
    return True


def stop_all_user_servers(username, reason="Account expired/blocked"):
    with SERVER_LOCK:
        sids = [sid for sid, s in SERVERS.items() if s.get('owner') == username]
    for sid in sids:
        if SERVERS.get(sid, {}).get('status') == 'running':
            stop_server_internal(sid, reason)


def is_user_active(username):
    users = load_users()
    u = users.get(username)
    if not u:
        return False, "Account not found", None
    if u.get('blocked'):
        return False, "Your account has been suspended by Admin", u
    exp = u.get('expires_at', 0)
    if exp and exp > 0 and time.time() > exp:
        stop_all_user_servers(username, "Account expired")
        return False, "Your VPS plan has expired! Contact Admin or redeem a code to renew.", u
    return True, "ok", u


# =========================================================
# BACKGROUND THREADS: KEEP-ALIVE, AUTO-RESTART, EXPIRY WATCH
# =========================================================
_BG_STARTED = False


def keep_alive_forever():
    """প্রতি ৫ মিনিটে পিং দিয়ে Render-কে সচল রাখে"""
    while True:
        time.sleep(300)
        try:
            render_url = os.environ.get("RENDER_EXTERNAL_URL")
            if render_url:
                ping_url = f"{render_url.rstrip('/')}/api/ping"
            else:
                port = os.environ.get("PORT", 8080)
                ping_url = f"http://127.0.0.1:{port}/api/ping"
            req = urllib.request.Request(
                ping_url,
                headers={'User-Agent': 'PrimeEstiak-KeepAlive-Bot/3.0'}
            )
            urllib.request.urlopen(req, timeout=10)
            print(f"[KeepAlive] ✅ Ping sent at {time.strftime('%Y-%m-%d %H:%M:%S')}")
        except Exception as e:
            print(f"[KeepAlive] ⚠️ Ping failed: {e}")


def auto_restart_stopped_servers():
    """বন্ধ হয়ে যাওয়া অটো-রিস্টার্ট সার্ভারগুলো প্রতি ৩০ সেকেন্ডে চেক করে চালু করে"""
    while True:
        time.sleep(30)
        try:
            with SERVER_LOCK:
                items = list(SERVERS.items())
            for server_id, server in items:
                if (
                    server.get('status') == 'stopped'
                    and server.get('auto_restart', False)
                    and not server.get('intentional_stop', True)
                ):
                    owner = server.get('owner', 'admin')
                    if owner != 'admin':
                        ok, _, _ = is_user_active(owner)
                        if not ok:
                            continue
                    print(f"[AutoRestart] 🔄 Restarting {server_id}")
                    start_server_internal(server_id, server)
        except Exception as e:
            print(f"[AutoRestart] ⚠️ Error: {e}")


def expiry_watcher():
    """প্রতি ৬০ সেকেন্ডে এক্সপায়ার হওয়া কাস্টমারদের সার্ভার অটো-স্টপ করে"""
    while True:
        time.sleep(60)
        try:
            users = load_users()
            now = time.time()
            for uname, u in users.items():
                exp = u.get('expires_at', 0)
                if (exp and exp > 0 and now > exp) or u.get('blocked'):
                    stop_all_user_servers(uname, "Plan expired / Account suspended")
        except Exception:
            pass


def start_background_threads():
    global _BG_STARTED
    if _BG_STARTED or os.environ.get("PRIME_ESTIAK_TESTING") == "1":
        return
    _BG_STARTED = True
    threading.Thread(target=keep_alive_forever, daemon=True).start()
    threading.Thread(target=auto_restart_stopped_servers, daemon=True).start()
    threading.Thread(target=expiry_watcher, daemon=True).start()


start_background_threads()


# =========================================================
# AUTH DECORATORS (STRICTLY SEPARATED ADMIN VS CUSTOMER)
# =========================================================
def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('logged_in') or session.get('role') != 'admin' or not session.get('is_secret'):
            if request.path.startswith('/admin/') and request.method == 'POST' and request.is_json:
                return jsonify({'error': 'Admin authentication required'}), 401
            flash('Admin access required', 'error')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated


def customer_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('logged_in') or session.get('role') != 'user':
            return redirect(url_for('login'))
        uname = session.get('username')
        ok, reason, _ = is_user_active(uname)
        if not ok:
            session.clear()
            flash(reason, 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def get_owned_server(server_id, username):
    with SERVER_LOCK:
        s = SERVERS.get(server_id)
        if not s or s.get('owner') != username:
            return None
        return s


def serialize_server(sid, s):
    return {
        'id': sid,
        'display_name': s.get('display_name', sid),
        'cmd': s.get('cmd', ''),
        'cwd': s.get('cwd', ''),
        'auto_restart': s.get('auto_restart', False),
        'restart_interval': s.get('restart_interval', '1h'),
        'status': s.get('status', 'stopped'),
        'path': s.get('path', ''),
        'last_start_time': s.get('last_start_time', 0),
        'owner': s.get('owner', 'admin')
    }


def sanitize_username(raw):
    cleaned = re.sub(r'[^a-zA-Z0-9_\-]', '', (raw or '').strip())
    return cleaned[:32]


def sanitize_server_name(raw):
    cleaned = re.sub(r'[^a-zA-Z0-9_\-]', '_', (raw or '').strip())
    cleaned = re.sub(r'_+', '_', cleaned).strip('_')
    return cleaned[:40]


def infer_start_command(filename):
    ext = os.path.splitext(filename.lower())[1]
    if ext == '.py':
        return f"python3 -u {filename}"
    if ext in ('.js', '.mjs', '.cjs'):
        return f"node {filename}"
    if ext == '.sh':
        return f"bash {filename}"
    return ""


def safe_extract_zip(zip_path, dest_dir):
    dest_real = os.path.realpath(dest_dir)
    with zipfile.ZipFile(zip_path, 'r') as zf:
        for member in zf.infolist():
            member_path = os.path.realpath(os.path.join(dest_dir, member.filename))
            if not member_path.startswith(dest_real):
                continue
            zf.extract(member, dest_dir)



def auto_detect_entry_command(project_dir):
    """Auto-detect main.py, bot.py, app.py, index.js, etc. after ZIP extraction."""
    priority_py = ['main.py', 'bot.py', 'app.py', 'run.py', 'start.py', 'server.py', 'index.py']
    priority_js = ['index.js', 'bot.js', 'app.js', 'main.js', 'server.js']
    priority_sh = ['start.sh', 'run.sh', 'main.sh']

    found_files = []
    for root, dirs, files in os.walk(project_dir):
        dirs[:] = [d for d in dirs if d not in ('__pycache__', 'node_modules', '.git')]
        rel_root = os.path.relpath(root, project_dir)
        depth = 0 if rel_root == '.' else len(rel_root.split(os.sep))
        if depth > 2:
            continue
        for fn in files:
            rel_path = fn if rel_root == '.' else os.path.join(rel_root, fn).replace('\\', '/')
            found_files.append((depth, fn.lower(), fn, rel_path))

    found_files.sort(key=lambda x: (x[0], x[1]))

    # Exact priority match for Python
    for target in priority_py:
        for depth, fn_low, fn, rel_path in found_files:
            if fn_low == target:
                return f"python3 -u {rel_path}", rel_path
    # Exact priority match for JS
    for target in priority_js:
        for depth, fn_low, fn, rel_path in found_files:
            if fn_low == target:
                return f"node {rel_path}", rel_path
    # Exact priority match for Shell
    for target in priority_sh:
        for depth, fn_low, fn, rel_path in found_files:
            if fn_low == target:
                return f"bash {rel_path}", rel_path
    # Fallback: first .py / .js / .sh file
    for depth, fn_low, fn, rel_path in found_files:
        if fn_low.endswith('.py'):
            return f"python3 -u {rel_path}", rel_path
        if fn_low.endswith(('.js', '.mjs', '.cjs')):
            return f"node {rel_path}", rel_path
        if fn_low.endswith('.sh'):
            return f"bash {rel_path}", rel_path
    return "", ""


def run_install_command(server_id, command):
    if server_id in SERVERS:
        append_log(server_id, f"📦 $ {command}")
        try:
            cwd = SERVERS[server_id].get('path') or BASE_DIR
            process = subprocess.Popen(
                command, shell=True, cwd=cwd,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1
            )
            for line in iter(process.stdout.readline, ''):
                if line:
                    append_log(server_id, line.rstrip())
            process.wait()
            append_log(server_id, f"✅ Package operation finished (exit {process.returncode}).")
        except Exception as e:
            append_log(server_id, f"❌ Error: {str(e)}")


def build_package_cmd(pkg_type, pkg_name, uninstall=False, allow_system=False):
    pkg_name = (pkg_name or '').strip()
    if not pkg_name or not re.match(r'^[A-Za-z0-9_.\-\[\]==<>!,@/:+ ]+$', pkg_name):
        return None, "Invalid package name"
    if any(bad in pkg_name for bad in (';', '&', '|', '`', '$(', '>', '<', '\n', '\r')):
        return None, "Unsafe characters in package name"
    if pkg_type == 'pip':
        return (f"{sys.executable} -m pip uninstall -y {pkg_name}" if uninstall
                else f"{sys.executable} -m pip install {pkg_name}"), None
    if pkg_type == 'npm':
        return (f"npm uninstall {pkg_name}" if uninstall
                else f"npm install {pkg_name}"), None
    if allow_system:
        if pkg_type == 'apt':
            return (f"apt-get remove -y {pkg_name}" if uninstall
                    else f"apt-get install -y {pkg_name}"), None
        if pkg_type == 'pkg':
            return (f"pkg uninstall -y {pkg_name}" if uninstall
                    else f"pkg install -y {pkg_name}"), None
    return None, "Unsupported package type (use pip or npm)"


# =========================================================
# PUBLIC STOREFRONT ROUTES (LANDING, PRICING, REDEEM)
# =========================================================
@app.route('/')
def landing():
    pricing = load_pricing()
    users = load_users()
    running_count = sum(1 for s in SERVERS.values() if s.get('status') == 'running')
    return render_template(
        'landing.html',
        config=CONFIG,
        colors=get_theme_colors(),
        pricing=pricing,
        total_users=len(users),
        total_servers=len(SERVERS),
        running_servers=running_count
    )


@app.route('/home')
def home_redirect():
    return redirect(url_for('landing'))


@app.route('/pricing')
def pricing_page():
    return render_template(
        'pricing.html',
        config=CONFIG,
        colors=get_theme_colors(),
        pricing=load_pricing()
    )


@app.route('/redeem', methods=['GET', 'POST'])
def redeem_page():
    error = None
    prefill_code = request.args.get('code', '').strip().upper()

    if request.method == 'POST':
        code_str = request.form.get('code', '').strip().upper()
        username = sanitize_username(request.form.get('username', ''))
        password = request.form.get('password', '').strip()
        prefill_code = code_str

        if not code_str:
            error = "Please enter a valid Redeem Code."
        elif not username or len(username) < 3:
            error = "Username must be at least 3 characters (letters, numbers, _ or -)."
        elif username.lower() in ('admin', 'owner', 'root', 'system'):
            error = "This username is reserved. Please choose another."
        elif not password or len(password) < 4:
            error = "Password must be at least 4 characters."
        else:
            with DATA_LOCK:
                codes = load_redeem_codes()
                c = codes.get(code_str)
                users = load_users()

                if not c or not c.get('active', True):
                    error = "Invalid or disabled Redeem Code."
                elif c.get('max_uses', 1) > 0 and c.get('used_count', 0) >= c.get('max_uses', 1):
                    error = "This Redeem Code has already reached its usage limit."
                elif username in users:
                    error = "Username already exists! Choose a different username or login to extend your plan."
                else:
                    hours = float(c.get('hours', 24))
                    expires_at = (time.time() + hours * 3600) if hours > 0 else 0
                    max_servers = int(c.get('max_servers', 3))
                    plan_name = c.get('plan', 'Pro VPS')

                    users[username] = {
                        'password': password,
                        'plan': plan_name,
                        'max_servers': max_servers,
                        'created_at': time.time(),
                        'expires_at': expires_at,
                        'token': secrets.token_urlsafe(18),
                        'blocked': False,
                        'notes': f"Created via Redeem Code: {code_str}",
                        'redeemed_codes': [code_str]
                    }
                    c['used_count'] = c.get('used_count', 0) + 1
                    used_by = c.get('used_by', [])
                    used_by.append({'user': username, 'at': time.strftime('%Y-%m-%d %H:%M:%S')})
                    c['used_by'] = used_by
                    if c.get('max_uses', 1) > 0 and c['used_count'] >= c['max_uses']:
                        c['active'] = False

                    save_users(users)
                    save_redeem_codes(codes)
                    os.makedirs(os.path.join(UPLOAD_FOLDER, username), exist_ok=True)

                    session.clear()
                    session.permanent = True
                    session['logged_in'] = True
                    session['role'] = 'user'
                    session['is_secret'] = False
                    session['username'] = username
                    flash(f"🎉 Welcome {username}! Plan '{plan_name}' activated successfully!", 'success')
                    return redirect(url_for('dashboard'))

    return render_template(
        'redeem.html',
        config=CONFIG,
        colors=get_theme_colors(),
        pricing=load_pricing(),
        error=error,
        prefill_code=prefill_code
    )


# =========================================================
# AUTH ROUTES (COMPLETELY SEPARATE CUSTOMER & ADMIN LOGIN)
# =========================================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('logged_in') and session.get('role') == 'user':
        ok, _, _ = is_user_active(session.get('username'))
        if ok:
            return redirect(url_for('dashboard'))
        session.clear()

    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            error = "Please enter both Username and Password."
        else:
            users = load_users()
            u = users.get(username)
            if not u or u.get('password') != password:
                error = "Invalid username or password."
            else:
                ok, reason, _ = is_user_active(username)
                if not ok:
                    error = reason
                else:
                    session.clear()
                    session.permanent = True
                    session['logged_in'] = True
                    session['role'] = 'user'
                    session['is_secret'] = False
                    session['username'] = username
                    return redirect(url_for('dashboard'))

    return render_template('login.html', error=error, config=CONFIG, colors=get_theme_colors(), pricing=load_pricing())


@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if session.get('logged_in') and session.get('role') == 'admin' and session.get('is_secret'):
        return redirect(url_for('admin_panel'))

    error = None
    if request.method == 'POST':
        password = request.form.get('password', '').strip()
        if password == get_admin_password():
            session.clear()
            session.permanent = True
            session['logged_in'] = True
            session['role'] = 'admin'
            session['is_secret'] = True
            session['username'] = 'admin'
            return redirect(url_for('admin_panel'))
        else:
            error = "Invalid Admin Password!"

    return render_template('admin_login.html', error=error, config=CONFIG, colors=get_theme_colors())


@app.route('/auto/<token>')
def auto_login(token):
    users = load_users()
    for uname, info in users.items():
        if info.get('token') == token:
            ok, reason, _ = is_user_active(uname)
            if not ok:
                return render_template('login.html', error=reason, config=CONFIG, colors=get_theme_colors(), pricing=load_pricing()), 403
            session.clear()
            session.permanent = True
            session['logged_in'] = True
            session['role'] = 'user'
            session['is_secret'] = False
            session['username'] = uname
            return redirect(url_for('dashboard'))
    return render_template('login.html', error="Invalid or revoked Auto-Login link.", config=CONFIG, colors=get_theme_colors(), pricing=load_pricing()), 404


@app.route('/logout')
def logout():
    was_admin = session.get('role') == 'admin'
    session.clear()
    if was_admin:
        return redirect(url_for('admin_login'))
    return redirect(url_for('landing'))


# =========================================================
# CUSTOMER PRIVATE DASHBOARD (/dashboard)
# =========================================================
@app.route('/dashboard')
@customer_required
def dashboard():
    username = session['username']
    users = load_users()
    user_info = users.get(username, {})
    cpu, ram = get_system_stats()
    my_servers = {}
    with SERVER_LOCK:
        for sid, s in SERVERS.items():
            if s.get('owner') == username:
                my_servers[sid] = serialize_server(sid, s)

    return render_template(
        'dashboard.html',
        username=username,
        user_info=user_info,
        servers=my_servers,
        total_count=len(my_servers),
        running_count=sum(1 for s in my_servers.values() if s['status'] == 'running'),
        max_servers=int(user_info.get('max_servers', 3)),
        expires_at=user_info.get('expires_at', 0),
        now=time.time(),
        cpu=cpu,
        ram=ram,
        config=CONFIG,
        colors=get_theme_colors(),
        pricing=load_pricing()
    )


@app.route('/dashboard/redeem', methods=['POST'])
@customer_required
def dashboard_redeem():
    username = session['username']
    code_str = request.form.get('code', '').strip().upper()
    if not code_str:
        return jsonify({'error': 'Please enter a redeem code'}), 400

    with DATA_LOCK:
        codes = load_redeem_codes()
        c = codes.get(code_str)
        users = load_users()
        u = users.get(username)
        if not u:
            return jsonify({'error': 'Account not found'}), 404
        if not c or not c.get('active', True):
            return jsonify({'error': 'Invalid or disabled redeem code'}), 400
        if c.get('max_uses', 1) > 0 and c.get('used_count', 0) >= c.get('max_uses', 1):
            return jsonify({'error': 'This redeem code has already been used'}), 400

        hours = float(c.get('hours', 24))
        if hours <= 0:
            u['expires_at'] = 0
        else:
            cur_exp = u.get('expires_at', 0)
            if cur_exp != 0:
                base = max(cur_exp, time.time())
                u['expires_at'] = base + hours * 3600

        code_max = int(c.get('max_servers', 3))
        if code_max == 0 or (u.get('max_servers', 1) != 0 and code_max > u.get('max_servers', 1)):
            u['max_servers'] = code_max
        u['plan'] = c.get('plan', u.get('plan', 'Pro VPS'))
        u.setdefault('redeemed_codes', []).append(code_str)

        c['used_count'] = c.get('used_count', 0) + 1
        c.setdefault('used_by', []).append({'user': username, 'at': time.strftime('%Y-%m-%d %H:%M:%S')})
        if c.get('max_uses', 1) > 0 and c['used_count'] >= c['max_uses']:
            c['active'] = False

        save_users(users)
        save_redeem_codes(codes)

    return jsonify({'status': 'ok', 'message': f"Code {code_str} applied! Plan updated to {u['plan']}."})


@app.route('/dashboard/change_password', methods=['POST'])
@customer_required
def dashboard_change_password():
    username = session['username']
    old_pw = request.form.get('old_password', '').strip()
    new_pw = request.form.get('new_password', '').strip()
    if len(new_pw) < 4:
        return jsonify({'error': 'New password must be at least 4 characters'}), 400
    with DATA_LOCK:
        users = load_users()
        u = users.get(username)
        if not u or u.get('password') != old_pw:
            return jsonify({'error': 'Current password is incorrect'}), 400
        u['password'] = new_pw
        save_users(users)
    return jsonify({'status': 'ok', 'message': 'Password updated successfully!'})


# --- CUSTOMER SERVER ACTIONS & FILE MANAGEMENT (STRICTLY ISOLATED) ---
@app.route('/create_server', methods=['POST'])
@customer_required
def create_server():
    username = session['username']
    users = load_users()
    u = users.get(username, {})
    max_srv = int(u.get('max_servers', 3))

    with SERVER_LOCK:
        owned_count = sum(1 for s in SERVERS.values() if s.get('owner') == username)
    if max_srv > 0 and owned_count >= max_srv:
        flash(f"Server limit reached ({owned_count}/{max_srv}). Upgrade your plan or delete an existing server.", 'error')
        return redirect(url_for('dashboard'))

    display_name = sanitize_server_name(request.form.get('server_name', ''))
    start_command = (request.form.get('start_command') or '').strip()
    if not display_name:
        flash("Valid server name is required.", 'error')
        return redirect(url_for('dashboard'))

    server_id = f"{username}__{display_name}"
    if server_id in SERVERS:
        flash("You already have a server with that name.", 'error')
        return redirect(url_for('dashboard'))

    server_path = os.path.join(UPLOAD_FOLDER, username, display_name)
    os.makedirs(server_path, exist_ok=True)

    uploaded_files = request.files.getlist('file')
    first_runnable = None
    for file in uploaded_files:
        if file and file.filename:
            safe_name = secure_filename(file.filename)
            if not safe_name:
                continue
            file_path = os.path.join(server_path, safe_name)
            file.save(file_path)
            if safe_name.lower().endswith('.zip'):
                try:
                    safe_extract_zip(file_path, server_path)
                except Exception:
                    pass
            elif not first_runnable and infer_start_command(safe_name):
                first_runnable = safe_name

    if not start_command:
        detected_cmd, detected_file = auto_detect_entry_command(server_path)
        if detected_cmd:
            start_command = detected_cmd
        elif first_runnable:
            start_command = infer_start_command(first_runnable)
        else:
            start_command = "python3 -u main.py"

    with SERVER_LOCK:
        SERVERS[server_id] = {
            'process': None,
            'display_name': display_name,
            'cmd': start_command,
            'cwd': '',
            'logs': [f"[{time.strftime('%H:%M:%S')}] 🚀 Server '{display_name}' created by {username}"],
            'auto_restart': True,
            'restart_interval': '1h',
            'last_start_time': 0,
            'status': 'stopped',
            'intentional_stop': True,
            'path': server_path,
            'owner': username
        }
    save_servers()
    flash(f"Server '{display_name}' created successfully!", 'success')
    return redirect(url_for('dashboard'))


@app.route('/action/<server_id>/<action>', methods=['GET', 'POST'])
@customer_required
def user_server_action(server_id, action):
    username = session['username']
    server = get_owned_server(server_id, username)
    if not server:
        return jsonify({'error': 'Server not found or access denied'}), 404

    if action == 'start':
        start_server_internal(server_id, server)
    elif action == 'stop':
        stop_server_internal(server_id, f"Stopped by {username}")
    elif action == 'restart':
        if not can_restart(server_id, is_admin=False):
            append_log(server_id, "⛔ Restart rate-limit reached! Wait a few minutes.")
        else:
            stop_server_internal(server_id, "Manual restart triggered...")
            time.sleep(0.5)
            start_server_internal(server_id, server)
    elif action == 'delete':
        stop_server_internal(server_id, "Deleted by user")
        if os.path.exists(server['path']):
            shutil.rmtree(server['path'], ignore_errors=True)
        with SERVER_LOCK:
            SERVERS.pop(server_id, None)
        save_servers()

    if request.method == 'POST' or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'status': 'ok'})
    return redirect(url_for('dashboard'))


@app.route('/files/<server_id>')
@customer_required
def user_list_files(server_id):
    server = get_owned_server(server_id, session['username'])
    if not server:
        return jsonify({'error': 'Server not found'}), 404
    return _list_files_response(server)


def _list_files_response(server):
    subpath = request.args.get('path', '').replace('..', '').strip('/')
    base_path = server['path']
    os.makedirs(base_path, exist_ok=True)
    full_path = os.path.join(base_path, subpath)
    if not os.path.realpath(full_path).startswith(os.path.realpath(base_path)) or not os.path.exists(full_path):
        full_path = base_path
        subpath = ''
    files = []
    for item in os.listdir(full_path):
        item_path = os.path.join(full_path, item)
        is_file = os.path.isfile(item_path)
        size = os.path.getsize(item_path) if is_file else 0
        if size < 1024:
            size_str = f"{size} B"
        elif size < 1024 * 1024:
            size_str = f"{size/1024:.1f} KB"
        else:
            size_str = f"{size/(1024*1024):.1f} MB"
        files.append({'name': item, 'size': size_str, 'raw_size': size, 'type': 'file' if is_file else 'dir'})
    files.sort(key=lambda x: (x['type'] != 'dir', x['name'].lower()))
    return jsonify({
        'files': files,
        'cmd': server.get('cmd', ''),
        'cwd': server.get('cwd', ''),
        'auto_restart': server.get('auto_restart', False),
        'restart_interval': server.get('restart_interval', '1h'),
        'current_path': subpath
    })


def _safe_target_path(server, subpath, filename=''):
    subpath = (subpath or '').replace('..', '').strip('/')
    filename = (filename or '').replace('..', '').strip('/')
    base_path = os.path.realpath(server['path'])
    target = os.path.realpath(os.path.join(base_path, subpath, filename)) if filename else os.path.realpath(os.path.join(base_path, subpath))
    if not (target == base_path or target.startswith(base_path + os.sep)):
        return None
    return target


@app.route('/download/<server_id>/<path:filename>')
@customer_required
def user_download_file(server_id, filename):
    server = get_owned_server(server_id, session['username'])
    if not server:
        return "Server not found", 404
    target = _safe_target_path(server, request.args.get('path', ''), filename)
    if not target or not os.path.isfile(target):
        return "File not found", 404
    return send_file(target, as_attachment=True)


@app.route('/delete_file/<server_id>/<path:filename>', methods=['GET', 'POST', 'DELETE'])
@customer_required
def user_delete_file(server_id, filename):
    server = get_owned_server(server_id, session['username'])
    if not server:
        return jsonify({'error': 'Server not found'}), 404
    target = _safe_target_path(server, request.args.get('path', ''), filename)
    if not target or target == os.path.realpath(server['path']) or not os.path.exists(target):
        return jsonify({'error': 'File not found'}), 404
    if os.path.isdir(target):
        shutil.rmtree(target)
    else:
        os.remove(target)
    return jsonify({'status': 'ok'})


@app.route('/file_content/<server_id>')
@customer_required
def user_file_content(server_id):
    server = get_owned_server(server_id, session['username'])
    if not server:
        return jsonify({'error': 'Server not found'}), 404
    target = _safe_target_path(server, request.args.get('path', ''), request.args.get('filename', ''))
    if not target or not os.path.isfile(target):
        return jsonify({'error': 'File not found'}), 404
    with open(target, 'r', encoding='utf-8', errors='replace') as f:
        return jsonify({'content': f.read()})


@app.route('/save_file/<server_id>', methods=['POST'])
@customer_required
def user_save_file(server_id):
    server = get_owned_server(server_id, session['username'])
    if not server:
        return jsonify({'error': 'Server not found'}), 404
    filename = request.form.get('filename', '')
    content = request.form.get('content')
    if not filename or content is None:
        return jsonify({'error': 'Missing data'}), 400
    target = _safe_target_path(server, request.form.get('path', ''), filename)
    if not target:
        return jsonify({'error': 'Invalid path'}), 400
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, 'w', encoding='utf-8') as f:
        f.write(content)
    return jsonify({'status': 'ok'})


@app.route('/create_file/<server_id>', methods=['POST'])
@customer_required
def user_create_file(server_id):
    server = get_owned_server(server_id, session['username'])
    if not server:
        return jsonify({'error': 'Server not found'}), 404
    filename = request.form.get('filename', '')
    content = request.form.get('content', '')
    if not filename:
        return jsonify({'error': 'Filename required'}), 400
    target = _safe_target_path(server, request.form.get('path', ''), filename)
    if not target:
        return jsonify({'error': 'Invalid path'}), 400
    if os.path.exists(target):
        return jsonify({'error': 'File already exists'}), 400
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, 'w', encoding='utf-8') as f:
        f.write(content)
    return jsonify({'status': 'ok'})


@app.route('/create_folder/<server_id>', methods=['POST'])
@customer_required
def user_create_folder(server_id):
    server = get_owned_server(server_id, session['username'])
    if not server:
        return jsonify({'error': 'Server not found'}), 404
    folder_name = request.form.get('name', '')
    if not folder_name:
        return jsonify({'error': 'Folder name required'}), 400
    target = _safe_target_path(server, request.form.get('path', ''), folder_name)
    if not target:
        return jsonify({'error': 'Invalid path'}), 400
    os.makedirs(target, exist_ok=True)
    return jsonify({'status': 'ok'})


@app.route('/upload/<server_id>', methods=['POST'])
@customer_required
def user_upload_file(server_id):
    server = get_owned_server(server_id, session['username'])
    if not server:
        return jsonify({'error': 'Server not found'}), 404
    files = request.files.getlist('file')
    if not files:
        return jsonify({'error': 'No file provided'}), 400
    target_dir = _safe_target_path(server, request.form.get('path', ''))
    if not target_dir:
        return jsonify({'error': 'Invalid path'}), 400
    os.makedirs(target_dir, exist_ok=True)
    saved = 0
    for f in files:
        if f and f.filename:
            safe_name = secure_filename(f.filename)
            if not safe_name:
                continue
            fpath = os.path.join(target_dir, safe_name)
            f.save(fpath)
            if safe_name.lower().endswith('.zip'):
                try:
                    safe_extract_zip(fpath, target_dir)
                except Exception:
                    pass
            saved += 1
    return jsonify({'status': 'ok', 'message': f'{saved} file(s) uploaded!'})


@app.route('/update_settings/<server_id>', methods=['POST'])
@customer_required
def user_update_settings(server_id):
    server = get_owned_server(server_id, session['username'])
    if not server:
        return jsonify({'error': 'Server not found'}), 404
    server['cmd'] = request.form.get('cmd', '').strip()
    server['cwd'] = request.form.get('cwd', '').strip()
    server['auto_restart'] = request.form.get('auto_restart') == 'true'
    server['restart_interval'] = request.form.get('restart_interval', '1h')
    append_log(server_id, "⚙️ Server settings updated")
    save_servers()
    return jsonify({'status': 'ok'})


@app.route('/install_pkg/<server_id>', methods=['POST'])
@customer_required
def user_install_pkg(server_id):
    server = get_owned_server(server_id, session['username'])
    if not server:
        return jsonify({'error': 'Server not found'}), 404
    cmd, err = build_package_cmd(request.form.get('type', 'pip'), request.form.get('name', ''), uninstall=False, allow_system=False)
    if err:
        return jsonify({'error': err}), 400
    threading.Thread(target=run_install_command, args=(server_id, cmd), daemon=True).start()
    return jsonify({'status': 'ok'})


@app.route('/uninstall_pkg/<server_id>', methods=['POST'])
@customer_required
def user_uninstall_pkg(server_id):
    server = get_owned_server(server_id, session['username'])
    if not server:
        return jsonify({'error': 'Server not found'}), 404
    cmd, err = build_package_cmd(request.form.get('type', 'pip'), request.form.get('name', ''), uninstall=True, allow_system=False)
    if err:
        return jsonify({'error': err}), 400
    threading.Thread(target=run_install_command, args=(server_id, cmd), daemon=True).start()
    return jsonify({'status': 'ok'})


@app.route('/get_logs/<server_id>')
@customer_required
def user_get_logs(server_id):
    if not get_owned_server(server_id, session['username']):
        return jsonify({'logs': '', 'error': 'Access denied'}), 404
    return jsonify({'logs': "\n".join(get_recent_logs(server_id))})


@app.route('/send_input/<server_id>', methods=['POST'])
@customer_required
def user_send_input(server_id):
    server = get_owned_server(server_id, session['username'])
    if not server:
        return jsonify({'status': 'error', 'message': 'Server not found'}), 404
    return _send_stdin(server_id, server, request.form.get('command', ''))


def _send_stdin(server_id, server, cmd):
    if not cmd:
        return jsonify({'status': 'error', 'message': 'No command provided'})
    proc = server.get('process')
    if not proc or proc.poll() is not None:
        return jsonify({'status': 'error', 'message': 'Process not running'})
    try:
        if proc.stdin and not proc.stdin.closed:
            proc.stdin.write(cmd + "\n")
            proc.stdin.flush()
            append_log(server_id, f"📝 Input: {cmd}")
            return jsonify({'status': 'ok'})
        return jsonify({'status': 'error', 'message': 'stdin closed'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})


@app.route('/server_info/<server_id>')
def server_info(server_id):
    if not session.get('logged_in'):
        return jsonify({'error': 'Unauthorized'}), 401
    s = SERVERS.get(server_id)
    if not s:
        return jsonify({'error': 'Not found'}), 404
    if session.get('role') != 'admin' and s.get('owner') != session.get('username'):
        return jsonify({'error': 'Forbidden'}), 403
    uptime = int(time.time() - s['last_start_time']) if s['status'] == 'running' and s.get('last_start_time', 0) > 0 else 0
    return jsonify({
        'status': s['status'],
        'auto_restart': s.get('auto_restart', False),
        'restart_interval': s.get('restart_interval', '1h'),
        'last_start_time': s.get('last_start_time', 0),
        'uptime': uptime
    })


@app.route('/system_stats')
def system_stats():
    if not session.get('logged_in'):
        return jsonify({'error': 'Unauthorized'}), 401
    cpu, ram = get_system_stats()
    return jsonify({'cpu': cpu, 'ram': ram})


@app.route('/telegram_bot', methods=['POST'])
@customer_required
def user_telegram_bot():
    username = session['username']
    users = load_users()
    u = users.get(username, {})
    max_srv = int(u.get('max_servers', 3))
    with SERVER_LOCK:
        owned_count = sum(1 for s in SERVERS.values() if s.get('owner') == username)
    if max_srv > 0 and owned_count >= max_srv:
        return jsonify({'error': f'Server limit reached ({owned_count}/{max_srv}).'}), 400

    token = (request.form.get('token') or '').strip()
    if not token or ':' not in token or len(token) < 35:
        return jsonify({'error': 'Invalid Telegram Bot Token format'}), 400

    display_name = f"tg_bot_{int(time.time())}"
    server_id = f"{username}__{display_name}"
    server_path = os.path.join(UPLOAD_FOLDER, username, display_name)
    os.makedirs(server_path, exist_ok=True)

    bot_lines = [
        "import json, time, platform, requests, telebot",
        "from datetime import datetime",
        f"BOT_TOKEN = {json.dumps(token)}",
        "bot = telebot.TeleBot(BOT_TOKEN)",
        "START_TIME = time.time()",
        "",
        "@bot.message_handler(commands=['start', 'help'])",
        "def send_welcome(message):",
        "    bot.reply_to(message, '🤖 *PRIME ESTIAK VPS MAX Telegram Bot*\\n\\nCommands:\\n🔹 `/ping` - Check status\\n🔹 `/uptime` - Show uptime\\n🔹 `/info` - System info\\n🔹 `/api <url>` - Fetch JSON API', parse_mode='Markdown')",
        "",
        "@bot.message_handler(commands=['ping'])",
        "def send_ping(message):",
        "    bot.reply_to(message, '🏓 Pong! Hosted 24/7 on PRIME ESTIAK VPS MAX!')",
        "",
        "@bot.message_handler(commands=['uptime'])",
        "def send_uptime(message):",
        "    sec = int(time.time() - START_TIME)",
        "    h, m, s = sec // 3600, (sec % 3600) // 60, sec % 60",
        "    bot.reply_to(message, f'⏱ *Bot Uptime:* {h}h {m}m {s}s', parse_mode='Markdown')",
        "",
        "@bot.message_handler(commands=['info'])",
        "def send_info(message):",
        "    bot.reply_to(message, f'📊 *System Info*\\n• OS: {platform.system()}\\n• Python: {platform.python_version()}\\n• Host: PRIME ESTIAK VPS MAX (@primeestiak71)', parse_mode='Markdown')",
        "",
        "@bot.message_handler(commands=['api'])",
        "def send_api(message):",
        "    args = message.text.split(maxsplit=1)",
        "    if len(args) < 2:",
        "        bot.reply_to(message, 'Usage: `/api https://api.github.com`', parse_mode='Markdown')",
        "        return",
        "    try:",
        "        r = requests.get(args[1].strip(), timeout=15)",
        "        txt = json.dumps(r.json(), indent=2, ensure_ascii=False) if 'json' in r.headers.get('content-type', '') else r.text",
        "        bot.reply_to(message, f'📡 Status: `{r.status_code}`\\n```json\\n{txt[:3500]}\\n```', parse_mode='Markdown')",
        "    except Exception as e:",
        "        bot.reply_to(message, f'❌ Error: `{e}`', parse_mode='Markdown')",
        "",
        "if __name__ == '__main__':",
        "    print('✅ PRIME ESTIAK Telegram Bot Started!')",
        "    bot.infinity_polling()",
    ]
    with open(os.path.join(server_path, 'bot.py'), 'w', encoding='utf-8') as f:
        f.write("\n".join(bot_lines) + "\n")
    with open(os.path.join(server_path, 'requirements.txt'), 'w', encoding='utf-8') as f:
        f.write("pyTelegramBotAPI==4.14.1\nrequests==2.31.0\n")

    with SERVER_LOCK:
        SERVERS[server_id] = {
            'process': None,
            'display_name': display_name,
            'cmd': f"{sys.executable} -u bot.py",
            'cwd': '',
            'logs': [
                f"[{time.strftime('%H:%M:%S')}] 🤖 Telegram Bot created!",
                f"[{time.strftime('%H:%M:%S')}] ▶️ Click Start to launch your bot."
            ],
            'auto_restart': True,
            'restart_interval': '24h',
            'last_start_time': 0,
            'status': 'stopped',
            'intentional_stop': True,
            'path': server_path,
            'owner': username
        }
    save_servers()
    return jsonify({'status': 'ok', 'server_name': display_name, 'server_id': server_id})


# =========================================================
# ADMIN CONTROL CENTER (/admin)
# =========================================================
@app.route('/admin')
@admin_required
def admin_panel():
    cpu, ram = get_system_stats()
    users = load_users()
    pricing = load_pricing()
    redeem_codes = load_redeem_codes()
    now = time.time()

    all_servers = {}
    user_server_counts = {}
    with SERVER_LOCK:
        for sid, s in SERVERS.items():
            ser = serialize_server(sid, s)
            all_servers[sid] = ser
            owner = ser['owner']
            user_server_counts[owner] = user_server_counts.get(owner, 0) + 1

    active_users = 0
    for uname, u in users.items():
        exp = u.get('expires_at', 0)
        if not u.get('blocked') and (exp == 0 or exp > now):
            active_users += 1

    return render_template(
        'admin.html',
        servers=all_servers,
        users=users,
        user_server_counts=user_server_counts,
        pricing=pricing,
        redeem_codes=redeem_codes,
        now=now,
        base_url=request.host_url.rstrip('/'),
        cpu=cpu,
        ram=ram,
        total_count=len(all_servers),
        running_count=sum(1 for s in all_servers.values() if s['status'] == 'running'),
        total_users=len(users),
        active_users=active_users,
        active_codes=sum(1 for c in redeem_codes.values() if c.get('active', True)),
        config=CONFIG,
        colors=get_theme_colors()
    )


# --- ADMIN: CUSTOMER MANAGEMENT ---
@app.route('/admin/users/create', methods=['POST'])
@admin_required
def admin_create_user():
    username = sanitize_username(request.form.get('username', ''))
    password = (request.form.get('password') or '').strip()
    plan = (request.form.get('plan') or 'Pro VPS').strip()
    notes = (request.form.get('notes') or '').strip()
    try:
        hours = float(request.form.get('hours', '24'))
    except ValueError:
        hours = 24.0
    try:
        max_servers = int(request.form.get('max_servers', '3'))
    except ValueError:
        max_servers = 3

    if not username or len(username) < 3:
        return jsonify({'error': 'Username must be at least 3 valid characters'}), 400
    if username.lower() in ('admin', 'owner', 'root'):
        return jsonify({'error': 'Reserved username'}), 400
    if not password or len(password) < 3:
        return jsonify({'error': 'Password must be at least 3 characters'}), 400

    with DATA_LOCK:
        users = load_users()
        if username in users:
            return jsonify({'error': 'Username already exists'}), 400
        users[username] = {
            'password': password,
            'plan': plan,
            'max_servers': max_servers,
            'created_at': time.time(),
            'expires_at': (time.time() + hours * 3600) if hours > 0 else 0,
            'token': secrets.token_urlsafe(18),
            'blocked': False,
            'notes': notes,
            'redeemed_codes': []
        }
        save_users(users)
    os.makedirs(os.path.join(UPLOAD_FOLDER, username), exist_ok=True)
    return jsonify({'status': 'ok', 'message': f"Customer '{username}' created!", 'auto_link': f"{request.host_url.rstrip('/')}/auto/{users[username]['token']}"})


@app.route('/admin/users/extend/<username>', methods=['POST'])
@admin_required
def admin_extend_user(username):
    try:
        hours = float(request.form.get('hours', '24'))
    except ValueError:
        return jsonify({'error': 'Invalid hours'}), 400
    lifetime = request.form.get('lifetime', 'false').lower() == 'true'
    with DATA_LOCK:
        users = load_users()
        if username not in users:
            return jsonify({'error': 'User not found'}), 404
        if lifetime or hours == 0:
            users[username]['expires_at'] = 0
        else:
            cur = users[username].get('expires_at', 0)
            base = max(cur if cur > 0 else time.time(), time.time())
            users[username]['expires_at'] = base + hours * 3600
        save_users(users)
    return jsonify({'status': 'ok', 'message': f"Updated validity for '{username}'!"})


@app.route('/admin/users/update/<username>', methods=['POST'])
@admin_required
def admin_update_user(username):
    with DATA_LOCK:
        users = load_users()
        if username not in users:
            return jsonify({'error': 'User not found'}), 404
        u = users[username]
        new_pw = (request.form.get('password') or '').strip()
        if new_pw:
            u['password'] = new_pw
        if request.form.get('plan') is not None:
            u['plan'] = request.form.get('plan').strip() or u.get('plan', 'Pro VPS')
        if request.form.get('max_servers') is not None:
            try:
                u['max_servers'] = int(request.form.get('max_servers'))
            except ValueError:
                pass
        if request.form.get('regen_token') == 'true':
            u['token'] = secrets.token_urlsafe(18)
        save_users(users)
    return jsonify({'status': 'ok', 'message': f"Customer '{username}' updated!"})


@app.route('/admin/users/toggle_block/<username>', methods=['POST'])
@admin_required
def admin_toggle_block_user(username):
    with DATA_LOCK:
        users = load_users()
        if username not in users:
            return jsonify({'error': 'User not found'}), 404
        new_state = not users[username].get('blocked', False)
        users[username]['blocked'] = new_state
        save_users(users)
    if new_state:
        stop_all_user_servers(username, "Account blocked by Admin")
    return jsonify({'status': 'ok', 'blocked': new_state, 'message': f"User '{username}' {'blocked' if new_state else 'unblocked'}!"})


@app.route('/admin/users/delete/<username>', methods=['POST'])
@admin_required
def admin_delete_user(username):
    with SERVER_LOCK:
        sids = [sid for sid, s in SERVERS.items() if s.get('owner') == username]
    for sid in sids:
        stop_server_internal(sid, "Owner deleted by Admin")
        with SERVER_LOCK:
            SERVERS.pop(sid, None)
    save_servers()
    user_folder = os.path.join(UPLOAD_FOLDER, username)
    if os.path.exists(user_folder):
        shutil.rmtree(user_folder, ignore_errors=True)
    with DATA_LOCK:
        users = load_users()
        users.pop(username, None)
        save_users(users)
    return jsonify({'status': 'ok', 'message': f"Customer '{username}' and all their servers deleted."})


# --- ADMIN: REDEEM CODE SYSTEM ---
@app.route('/admin/redeem/create', methods=['POST'])
@admin_required
def admin_create_redeem():
    custom_code = re.sub(r'[^A-Za-z0-9\-]', '', (request.form.get('code') or '').strip().upper())
    plan = (request.form.get('plan') or 'Pro VPS').strip()
    try:
        hours = float(request.form.get('hours', '720'))
    except ValueError:
        hours = 720.0
    try:
        max_servers = int(request.form.get('max_servers', '5'))
    except ValueError:
        max_servers = 5
    try:
        max_uses = int(request.form.get('max_uses', '1'))
    except ValueError:
        max_uses = 1
    try:
        count = max(1, min(20, int(request.form.get('count', '1'))))
    except ValueError:
        count = 1

    created = []
    with DATA_LOCK:
        codes = load_redeem_codes()
        if custom_code:
            if custom_code in codes:
                return jsonify({'error': 'This redeem code already exists'}), 400
            codes[custom_code] = {
                'code': custom_code,
                'plan': plan,
                'hours': hours,
                'max_servers': max_servers,
                'max_uses': max_uses,
                'used_count': 0,
                'used_by': [],
                'active': True,
                'created_at': time.strftime('%Y-%m-%d %H:%M')
            }
            created.append(custom_code)
        else:
            for _ in range(count):
                while True:
                    gen = f"ESTIAK-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}"
                    if gen not in codes:
                        break
                codes[gen] = {
                    'code': gen,
                    'plan': plan,
                    'hours': hours,
                    'max_servers': max_servers,
                    'max_uses': max_uses,
                    'used_count': 0,
                    'used_by': [],
                    'active': True,
                    'created_at': time.strftime('%Y-%m-%d %H:%M')
                }
                created.append(gen)
        save_redeem_codes(codes)
    return jsonify({'status': 'ok', 'codes': created, 'message': f"Created {len(created)} redeem code(s)!"})


@app.route('/admin/redeem/toggle/<code>', methods=['POST'])
@admin_required
def admin_toggle_redeem(code):
    code = code.upper()
    with DATA_LOCK:
        codes = load_redeem_codes()
        if code not in codes:
            return jsonify({'error': 'Code not found'}), 404
        codes[code]['active'] = not codes[code].get('active', True)
        save_redeem_codes(codes)
    return jsonify({'status': 'ok', 'active': codes[code]['active']})


@app.route('/admin/redeem/delete/<code>', methods=['POST'])
@admin_required
def admin_delete_redeem(code):
    code = code.upper()
    with DATA_LOCK:
        codes = load_redeem_codes()
        codes.pop(code, None)
        save_redeem_codes(codes)
    return jsonify({'status': 'ok'})


# --- ADMIN: PRICING & STOREFRONT EDITOR ---
@app.route('/admin/pricing/save', methods=['POST'])
@admin_required
def admin_save_pricing():
    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({'error': 'Invalid JSON payload'}), 400
    pricing = load_pricing()
    pricing['currency'] = (payload.get('currency') or '৳').strip()
    pricing['currency_code'] = (payload.get('currency_code') or 'BDT').strip()
    pricing['telegram'] = (payload.get('telegram') or '@primeestiak71').strip()
    pricing['telegram_url'] = (payload.get('telegram_url') or 'https://t.me/primeestiak71').strip()
    pricing['phone'] = (payload.get('phone') or '01748366035').strip()
    pricing['bkash_number'] = (payload.get('bkash_number') or '01748366035').strip()
    pricing['payment_note'] = (payload.get('payment_note') or '').strip()

    cleaned_plans = []
    for idx, p in enumerate(payload.get('plans', [])):
        name = (p.get('name') or '').strip()
        if not name:
            continue
        try:
            hours = float(p.get('hours', 24))
        except (ValueError, TypeError):
            hours = 24
        try:
            max_srv = int(p.get('max_servers', 3))
        except (ValueError, TypeError):
            max_srv = 3
        cleaned_plans.append({
            'id': p.get('id') or f"plan_{idx+1}",
            'name': name,
            'duration': (p.get('duration') or '30 Days').strip(),
            'hours': hours,
            'price': str(p.get('price', '0')).strip(),
            'max_servers': max_srv,
            'popular': bool(p.get('popular', False)),
            'badge': (p.get('badge') or '').strip(),
            'features': (p.get('features') or '').strip()
        })
    pricing['plans'] = cleaned_plans
    save_pricing(pricing)
    return jsonify({'status': 'ok', 'message': 'Pricing & Storefront updated live!'})


# --- ADMIN: SERVER MANAGEMENT (OWN + ALL CUSTOMERS) ---
@app.route('/admin/create_server', methods=['POST'])
@admin_required
def admin_create_server():
    owner = sanitize_username(request.form.get('owner', 'admin')) or 'admin'
    if owner != 'admin':
        users = load_users()
        if owner not in users:
            owner = 'admin'

    display_name = sanitize_server_name(request.form.get('server_name', ''))
    start_command = (request.form.get('start_command') or '').strip()
    if not display_name:
        flash('Valid server name is required', 'error')
        return redirect(url_for('admin_panel'))

    server_id = display_name if owner == 'admin' else f"{owner}__{display_name}"
    if server_id in SERVERS:
        flash('Server name already exists for this owner', 'error')
        return redirect(url_for('admin_panel'))

    server_path = os.path.join(UPLOAD_FOLDER, owner, display_name)
    os.makedirs(server_path, exist_ok=True)

    first_runnable = None
    for file in request.files.getlist('file'):
        if file and file.filename:
            safe_name = secure_filename(file.filename)
            if not safe_name:
                continue
            fpath = os.path.join(server_path, safe_name)
            file.save(fpath)
            if safe_name.lower().endswith('.zip'):
                try:
                    safe_extract_zip(fpath, server_path)
                except Exception:
                    pass
            elif not first_runnable and infer_start_command(safe_name):
                first_runnable = safe_name

    if not start_command:
        detected_cmd, detected_file = auto_detect_entry_command(server_path)
        if detected_cmd:
            start_command = detected_cmd
        elif first_runnable:
            start_command = infer_start_command(first_runnable)
        else:
            start_command = "python3 -u main.py"

    with SERVER_LOCK:
        SERVERS[server_id] = {
            'process': None,
            'display_name': display_name,
            'cmd': start_command,
            'cwd': '',
            'logs': [f"[{time.strftime('%H:%M:%S')}] 🚀 Server '{display_name}' deployed by Admin (owner: {owner})"],
            'auto_restart': True,
            'restart_interval': '1h',
            'last_start_time': 0,
            'status': 'stopped',
            'intentional_stop': True,
            'path': server_path,
            'owner': owner
        }
    save_servers()
    return redirect(url_for('admin_panel') + '#servers')


@app.route('/admin/action/<server_id>/<action>', methods=['GET', 'POST'])
@admin_required
def admin_server_action(server_id, action):
    if server_id not in SERVERS:
        return jsonify({'error': 'Server not found'}), 404
    server = SERVERS[server_id]
    if action == 'start':
        start_server_internal(server_id, server)
    elif action == 'stop':
        stop_server_internal(server_id, "Stopped by Admin")
    elif action == 'restart':
        stop_server_internal(server_id, "Manual restart by Admin...")
        time.sleep(0.5)
        start_server_internal(server_id, server)
    elif action == 'delete':
        stop_server_internal(server_id, "Deleted by Admin")
        if os.path.exists(server['path']):
            shutil.rmtree(server['path'], ignore_errors=True)
        with SERVER_LOCK:
            SERVERS.pop(server_id, None)
        save_servers()

    if request.method == 'POST' or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'status': 'ok'})
    return redirect(url_for('admin_panel') + '#servers')


@app.route('/admin/files/<server_id>')
@admin_required
def admin_list_files(server_id):
    if server_id not in SERVERS:
        return jsonify({'error': 'Server not found'}), 404
    return _list_files_response(SERVERS[server_id])


@app.route('/admin/download/<server_id>/<path:filename>')
@admin_required
def admin_download_file(server_id, filename):
    if server_id not in SERVERS:
        return "Server not found", 404
    target = _safe_target_path(SERVERS[server_id], request.args.get('path', ''), filename)
    if not target or not os.path.isfile(target):
        return "File not found", 404
    return send_file(target, as_attachment=True)


@app.route('/admin/delete_file/<server_id>/<path:filename>', methods=['GET', 'POST', 'DELETE'])
@admin_required
def admin_delete_file(server_id, filename):
    if server_id not in SERVERS:
        return jsonify({'error': 'Server not found'}), 404
    target = _safe_target_path(SERVERS[server_id], request.args.get('path', ''), filename)
    if not target or target == os.path.realpath(SERVERS[server_id]['path']) or not os.path.exists(target):
        return jsonify({'error': 'File not found'}), 404
    if os.path.isdir(target):
        shutil.rmtree(target)
    else:
        os.remove(target)
    return jsonify({'status': 'ok'})


@app.route('/admin/file_content/<server_id>')
@admin_required
def admin_file_content(server_id):
    if server_id not in SERVERS:
        return jsonify({'error': 'Server not found'}), 404
    target = _safe_target_path(SERVERS[server_id], request.args.get('path', ''), request.args.get('filename', ''))
    if not target or not os.path.isfile(target):
        return jsonify({'error': 'File not found'}), 404
    with open(target, 'r', encoding='utf-8', errors='replace') as f:
        return jsonify({'content': f.read()})


@app.route('/admin/save_file/<server_id>', methods=['POST'])
@admin_required
def admin_save_file(server_id):
    if server_id not in SERVERS:
        return jsonify({'error': 'Server not found'}), 404
    filename = request.form.get('filename', '')
    content = request.form.get('content')
    if not filename or content is None:
        return jsonify({'error': 'Missing data'}), 400
    target = _safe_target_path(SERVERS[server_id], request.form.get('path', ''), filename)
    if not target:
        return jsonify({'error': 'Invalid path'}), 400
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, 'w', encoding='utf-8') as f:
        f.write(content)
    return jsonify({'status': 'ok'})


@app.route('/admin/upload/<server_id>', methods=['POST'])
@admin_required
def admin_upload_file(server_id):
    if server_id not in SERVERS:
        return jsonify({'error': 'Server not found'}), 404
    target_dir = _safe_target_path(SERVERS[server_id], request.form.get('path', ''))
    if not target_dir:
        return jsonify({'error': 'Invalid path'}), 400
    os.makedirs(target_dir, exist_ok=True)
    saved = 0
    for f in request.files.getlist('file'):
        if f and f.filename:
            safe_name = secure_filename(f.filename)
            if not safe_name:
                continue
            fpath = os.path.join(target_dir, safe_name)
            f.save(fpath)
            if safe_name.lower().endswith('.zip'):
                try:
                    safe_extract_zip(fpath, target_dir)
                except Exception:
                    pass
            saved += 1
    return jsonify({'status': 'ok', 'message': f'{saved} file(s) uploaded!'})


@app.route('/admin/get_logs/<server_id>')
@admin_required
def admin_get_logs(server_id):
    return jsonify({'logs': "\n".join(get_recent_logs(server_id))})


@app.route('/admin/send_input/<server_id>', methods=['POST'])
@admin_required
def admin_send_input(server_id):
    if server_id not in SERVERS:
        return jsonify({'status': 'error', 'message': 'Server not found'}), 404
    return _send_stdin(server_id, SERVERS[server_id], request.form.get('command', ''))


@app.route('/admin/update_settings/<server_id>', methods=['POST'])
@admin_required
def admin_update_settings(server_id):
    if server_id not in SERVERS:
        return jsonify({'error': 'Server not found'}), 404
    SERVERS[server_id]['cmd'] = request.form.get('cmd', '').strip()
    SERVERS[server_id]['cwd'] = request.form.get('cwd', '').strip()
    SERVERS[server_id]['auto_restart'] = request.form.get('auto_restart') == 'true'
    SERVERS[server_id]['restart_interval'] = request.form.get('restart_interval', '1h')
    append_log(server_id, "⚙️ Settings updated by Admin")
    save_servers()
    return jsonify({'status': 'ok'})


@app.route('/admin/install_pkg/<server_id>', methods=['POST'])
@admin_required
def admin_install_pkg(server_id):
    if server_id not in SERVERS:
        return jsonify({'error': 'Server not found'}), 404
    cmd, err = build_package_cmd(request.form.get('type', 'pip'), request.form.get('name', ''), uninstall=False, allow_system=True)
    if err:
        return jsonify({'error': err}), 400
    threading.Thread(target=run_install_command, args=(server_id, cmd), daemon=True).start()
    return jsonify({'status': 'ok'})


@app.route('/admin/uninstall_pkg/<server_id>', methods=['POST'])
@admin_required
def admin_uninstall_pkg(server_id):
    if server_id not in SERVERS:
        return jsonify({'error': 'Server not found'}), 404
    cmd, err = build_package_cmd(request.form.get('type', 'pip'), request.form.get('name', ''), uninstall=True, allow_system=True)
    if err:
        return jsonify({'error': err}), 400
    threading.Thread(target=run_install_command, args=(server_id, cmd), daemon=True).start()
    return jsonify({'status': 'ok'})


@app.route('/admin/update_config', methods=['POST'])
@admin_required
def admin_update_config():
    site_title = request.form.get('site_title')
    site_header = request.form.get('site_header')
    icon_url = request.form.get('icon_url')
    theme = request.form.get('theme')
    font_family = request.form.get('font_family')
    new_admin_pw = (request.form.get('new_admin_password') or '').strip()

    if site_title:
        CONFIG['site_title'] = site_title.strip()
    if site_header:
        CONFIG['site_header'] = site_header.strip()
    if icon_url:
        CONFIG['icon_url'] = icon_url.strip()
    if theme and theme in CONFIG['colors']:
        CONFIG['theme'] = theme
    if font_family and font_family in CONFIG['fonts']:
        CONFIG['font_family'] = font_family
    if new_admin_pw:
        if len(new_admin_pw) < 4:
            return jsonify({'error': 'Admin password must be at least 4 characters'}), 400
        CONFIG['passwords']['secret'] = new_admin_pw

    save_config(CONFIG)
    return jsonify({'status': 'ok', 'message': 'Settings saved!'})


# =========================================================
# KEEP-ALIVE & HEALTH ENDPOINTS (RENDER 24/7 ACTIVE)
# =========================================================
@app.route('/api/ping')
def ping():
    return jsonify({
        "status": "alive",
        "time": time.time(),
        "servers": len(SERVERS),
        "running": sum(1 for s in SERVERS.values() if s.get('status') == 'running')
    })


@app.route('/ping')
def ping_simple():
    return "alive"


@app.route('/json')
def json_alive():
    return jsonify({"status": "alive", "time": time.time()})


@app.route('/health')
@app.route('/healthz')
def health_check():
    return jsonify({
        "status": "healthy",
        "servers": len(SERVERS),
        "running": sum(1 for s in SERVERS.values() if s.get('status') == 'running'),
        "users": len(load_users()),
        "uptime": int(time.time() - APP_START_TIME)
    })


@app.errorhandler(404)
def not_found(e):
    if session.get('logged_in') and session.get('role') == 'admin':
        return redirect(url_for('admin_panel'))
    if session.get('logged_in') and session.get('role') == 'user':
        return redirect(url_for('dashboard'))
    return redirect(url_for('landing'))


@app.errorhandler(500)
def server_error(e):
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    debug = os.environ.get('DEBUG', 'False').lower() == 'true'
    print("=" * 55)
    print("⚡ PRIME ESTIAK VPS MAX PREMIUM — Starting...")
    print("=" * 55)
    print(f"Port           : {port}")
    print(f"Storefront     : http://localhost:{port}/")
    print(f"Customer Login : http://localhost:{port}/login")
    print(f"Admin Login    : http://localhost:{port}/admin_login")
    print(f"Redeem Code    : http://localhost:{port}/redeem")
    print("✅ Keep Alive (5m), Auto Restart (30s), Expiry Watch (60s) ACTIVE")
    print("=" * 55)
    app.run(host='0.0.0.0', port=port, debug=debug, threaded=True)
