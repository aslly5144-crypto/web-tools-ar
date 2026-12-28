#!/usr/bin/env python3
"""Local-only setup form for automation credentials.

Listens on 127.0.0.1 only. Saves accounts.json and api_key.txt next to this
script (both gitignored). Nothing is sent anywhere or printed to logs.
"""

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(BASE, "accounts.json")
KEY_FILE = os.path.join(BASE, "api_key.txt")

PAGE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>إعداد الأتمتة</title>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700;800&display=swap" rel="stylesheet">
<style>
  body{margin:0;background:#f4f6f8;font-family:'Cairo',sans-serif;color:#1a1f2b;display:grid;place-items:center;min-height:100vh;padding:20px;box-sizing:border-box}
  .card{background:#fff;max-width:520px;width:100%;padding:32px;border-radius:18px;box-shadow:0 10px 35px rgba(0,0,0,.08)}
  h1{margin:0 0 8px;font-size:26px;font-weight:800}
  p{margin:0 0 22px;color:#5b6472;line-height:1.7;font-size:15px}
  label{display:block;font-weight:700;margin:16px 0 6px;font-size:15px}
  input{width:100%;box-sizing:border-box;padding:12px 14px;border:1px solid #d5dbe3;border-radius:10px;font:inherit;direction:ltr;text-align:left}
  button{margin-top:24px;width:100%;background:#1f7a5a;color:#fff;border:0;border-radius:10px;padding:14px;font:inherit;font-weight:800;font-size:17px;cursor:pointer}
  button:hover{background:#176549}
  .note{margin-top:18px;background:#eef7f2;border-radius:10px;padding:12px 14px;font-size:13px;color:#1f6a4f;line-height:1.7}
  .ok{background:#e5f7ee;border:1px solid #a8dfc2;padding:18px;border-radius:12px;color:#145c42;font-weight:700;line-height:1.8}
  a{color:#2f5ea6}
</style>
</head>
<body>
<div class="card">
  <h1>إعداد الرد التلقائي بـ Claude</h1>
  <p>اكتب البيانات هنا وهحفظها على جهازك بس. البيانات مش بتتبعت لأي مكان ومش بتتكتب في الشات.</p>
  <form method="POST" action="/save">
    <label>1) إيميلك (اللي رسائل العملاء بتوصل عليه)</label>
    <input name="email" type="email" required placeholder="name@gmail.com" autocomplete="off">

    <label>2) App Password بتاع الإيميل (مش باسورد الحساب العادي)</label>
    <input name="app_password" type="password" required placeholder="من myaccount.google.com/apppasswords" autocomplete="off">

    <label>3) مفتاح Claude API (اختياري — سيبه فاضي للرد الثابت المجاني)</label>
    <input name="api_key" type="password" placeholder="sk-ant-... (اختياري)" autocomplete="off">

    <button type="submit">احفظ وابدأ الأتمتة</button>
  </form>
  <div class="note">
    ملاحظة: لو محتاج App Password: افتح <a href="https://myaccount.google.com/apppasswords" target="_blank">myaccount.google.com/apppasswords</a> (بعد تفعيل التحقق بخطوتين)، اختار Mail + Windows Computer.<br>
    ولو محتاج مفتاح Claude: <a href="https://console.anthropic.com/settings/keys" target="_blank">console.anthropic.com/settings/keys</a>.
  </div>
</div>
</body>
</html>
"""

SUCCESS = """<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="UTF-8"><title>تم الحفظ</title>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap" rel="stylesheet">
<style>body{margin:0;background:#f4f6f8;font-family:'Cairo',sans-serif;display:grid;place-items:center;min-height:100vh;padding:20px}
.card{background:#fff;max-width:500px;padding:32px;border-radius:18px;box-shadow:0 10px 35px rgba(0,0,0,.08)}
.ok{background:#e5f7ee;border:1px solid #a8dfc2;padding:20px;border-radius:12px;color:#145c42;line-height:1.9}
p{color:#5b6472;line-height:1.8}</style></head><body><div class="card">
<div class="ok">تم الحفظ ✅<br>الأتمتة هتبدأ تلقائيًا خلال ثواني، وClaude هيرد على أي رسالة جديدة في إيميلك.</div>
<p>تقدر تغيّر البيانات في أي وقت من نفس الصفحة.</p>
<a href="/">رجوع للنموذج</a></div></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # never log request bodies or credentials

    def _bad(self, msg):
        body = (
            "<!DOCTYPE html><html lang='ar' dir='rtl'><head><meta charset='utf-8'><title>تنبيه</title>"
            "<style>body{font-family:sans-serif;background:#fff5f5;padding:30px}"
            ".box{max-width:520px;margin:auto;background:#fff;border:2px solid #e53e3e;padding:24px;border-radius:12px;line-height:1.8;color:#742a2a;font-weight:700}"
            "a{display:inline-block;margin-top:16px;color:#2b6cb0}</style></head>"
            f"<body><div class='box'>{msg}<br><a href='/'>رجوع للنموذج</a></div></body></html>"
        ).encode("utf-8")
        self.send_response(400)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        body = PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        data = {k: v[0].strip() for k, v in parse_qs(raw).items()}
        email = data.get("email", "")
        password = data.get("app_password", "")
        api_key = data.get("api_key", "")

        pw_clean = password.replace(" ", "")
        if not email or "@" not in email or not password:
            msg = "الإيميل وApp Password مطلوبين. ارجع وحاول تاني."
            self._bad(msg)
            return
        if len(pw_clean) != 16 or not pw_clean.isalnum():
            msg = (
                "ده مش App Password! الكود المطلوب بيكون 16 حرف (مش باسورد حسابك العادي). "
                "افتح myaccount.google.com/apppasswords وأنشئ كلمة مرور تطبيق جديدة، ثم الصق الـ 16 حرف هنا. "
                "وبما إنك كتبت باسوردك العادي هنا، يُنصح تغيّره من إعدادات حسابك."
            )
            self._bad(msg)
            return

        accounts = [{
            "preset": "gmail",
            "email": email,
            "password": password,
            "imap_host": "imap.gmail.com",
            "imap_port": 993,
            "smtp_host": "smtp.gmail.com",
            "smtp_port": 465,
            "smtp_ssl": True,
            "enabled": True,
        }]
        with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
            json.dump(accounts, f, ensure_ascii=False, indent=2)
        if api_key:
            with open(KEY_FILE, "w", encoding="utf-8") as f:
                f.write(api_key + "\n")
            try:
                os.chmod(KEY_FILE, 0o600)
            except OSError:
                pass

        body = SUCCESS.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print("Setup page: http://127.0.0.1:8765", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
