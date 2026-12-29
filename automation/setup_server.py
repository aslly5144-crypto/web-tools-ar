#!/usr/bin/env python3
"""Local-only setup form for automation credentials.

Listens on 127.0.0.1 only. Verifies the App Password by logging into IMAP
before saving accounts.json / api_key.txt (both gitignored).
Nothing is sent anywhere except Google's own IMAP server for verification.
"""

import imaplib
import json
import os
import ssl
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(BASE, "accounts.json")
KEY_FILE = os.path.join(BASE, "api_key.txt")

PRESETS = {
    "gmail.com":   ("gmail",   "imap.gmail.com",         "smtp.gmail.com",         465, True),
    "googlemail.com": ("gmail", "imap.gmail.com",        "smtp.gmail.com",         465, True),
    "outlook.com": ("outlook", "outlook.office365.com",  "smtp.office365.com",     587, False),
    "hotmail.com": ("outlook", "outlook.office365.com",  "smtp.office365.com",     587, False),
    "yahoo.com":   ("yahoo",   "imap.mail.yahoo.com",    "smtp.mail.yahoo.com",    465, True),
    "zoho.com":    ("zoho",    "imap.zoho.com",          "smtp.zoho.com",          465, True),
}

PAGE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>إعداد الأتمتة</title>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700;800&display=swap" rel="stylesheet">
<style>
  body{margin:0;background:#f4f6f8;font-family:'Cairo',sans-serif;color:#1a1f2b;display:grid;place-items:center;min-height:100vh;padding:20px;box-sizing:border-box}
  .card{background:#fff;max-width:540px;width:100%;padding:32px;border-radius:18px;box-shadow:0 10px 35px rgba(0,0,0,.08)}
  h1{margin:0 0 8px;font-size:26px;font-weight:800}
  p{margin:0 0 22px;color:#5b6472;line-height:1.7;font-size:15px}
  label{display:block;font-weight:700;margin:16px 0 6px;font-size:15px}
  input{width:100%;box-sizing:border-box;padding:12px 14px;border:1px solid #d5dbe3;border-radius:10px;font:inherit;direction:ltr;text-align:left}
  button{margin-top:24px;width:100%;background:#1f7a5a;color:#fff;border:0;border-radius:10px;padding:14px;font:inherit;font-weight:800;font-size:17px;cursor:pointer}
  button:hover{background:#176549}
  .note{margin-top:18px;background:#fff7e6;border:1px solid #f0d48a;border-radius:10px;padding:12px 14px;font-size:13px;color:#6b4f00;line-height:1.8}
  a{color:#2f5ea6}
</style>
</head>
<body>
<div class="card">
  <h1>إعداد الرد التلقائي</h1>
  <p>البيانات بتتفحص مع جوجل مباشرة وبتتسجّل على جهازك بس (مش بتتبعت لأي مكان تاني). <b>اكتب الكود نفسه، مش اسم المفتاح.</b></p>
  <form method="POST" action="/save">
    <label>1) إيميلك</label>
    <input name="email" type="email" required placeholder="name@gmail.com" autocomplete="off" value="medomedonazih@gmail.com">

    <label>2) كود App Password (16 حرف تطلع لك جوجل في مربع — مش اسم المفتاح)</label>
    <input name="app_password" type="password" required placeholder="abcd efgh ijkl mnop" autocomplete="off">

    <label>3) مفتاح Claude API (اختياري — سيبه فاضي للرد المجاني)</label>
    <input name="api_key" type="password" placeholder="sk-ant-... (اختياري)" autocomplete="off">

    <button type="submit">احفظ وابدأ الأتمتة</button>
  </form>
  <div class="note">
    <b>لو صفحة App Passwords بيظهر لك: «الإعداد الذي تبحث عنه غير متاح»:</b><br>
    لسه «التحقق بخطوتين» مش مفعّل على حسابك. فعّلها الأول من <a href="https://myaccount.google.com/signinoptions/two-step-verification" target="_blank">التحقق بخطوتين</a>، وبعدين افتح <a href="https://myaccount.google.com/apppasswords" target="_blank">App Passwords</a> واكتب أي اسم في خانة «اسم التطبيق» واضغط إنشاء — هيطلع لك <b>كود من 16 حرف</b> (مثلاً abcd efgh ijkl mnop). هذا الكود هو اللي بتحطه في خانة 2.
  </div>
</div>
</body>
</html>
"""

SUCCESS = """<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="UTF-8"><title>تم الحفظ</title>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap" rel="stylesheet">
<style>body{margin:0;background:#f4f6f8;font-family:'Cairo',sans-serif;display:grid;place-items:center;min-height:100vh;padding:20px}
.card{background:#fff;max-width:520px;padding:32px;border-radius:18px;box-shadow:0 10px 35px rgba(0,0,0,.08)}
.ok{background:#e5f7ee;border:1px solid #a8dfc2;padding:20px;border-radius:12px;color:#145c42;line-height:1.9}
p{color:#5b6472;line-height:1.8}</style></head><body><div class="card">
<div class="ok">تم الحفظ والتأكد من البيانات ✅<br>السكربت شغّال في الخلفية وهيستلم البيانات الجديدة تلقائيًا، ويرد على كل رسالة جديدة في إيميلك ويسجّل العميل.</div>
<p>تقدر تقفل الصفحة دي وتمشي.</p></div></body></html>"""


def preset_for(email):
    domain = email.split("@")[-1].lower()
    cfg = PRESETS.get(domain, PRESETS["gmail.com"])
    name, imap_host, smtp_host, smtp_port, smtp_ssl = cfg
    return name, imap_host, 993, smtp_host, smtp_port, smtp_ssl


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _html(self, status, html):
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _bad(self, msg):
        html = (
            "<!DOCTYPE html><html lang='ar' dir='rtl'><head><meta charset='utf-8'><title>لم يتم الحفظ</title>"
            "<link href='https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap' rel='stylesheet'>"
            "<style>body{margin:0;background:#fff5f5;font-family:'Cairo',sans-serif;padding:24px}"
            ".box{max-width:540px;margin:auto;background:#fff;border:2px solid #e53e3e;padding:24px;border-radius:12px;line-height:1.9;color:#742a2a}"
            "a{display:inline-block;margin-top:14px;color:#2b6cb0;font-weight:700}</style></head>"
            f"<body><div class='box'><b>لم يتم الحفظ:</b><br>{msg}<br>"
            "<a href='/'>رجوع للنموذج</a></div></body></html>"
        )
        self._html(400, html)

    def do_GET(self):
        self._html(200, PAGE)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        data = {k: v[0].strip() for k, v in parse_qs(raw).items()}
        email = data.get("email", "")
        password = data.get("app_password", "")
        api_key = data.get("api_key", "")

        if not email or "@" not in email or not password:
            self._bad("اكتب الإيميل وكود App Password.")
            return

        _, imap_host, imap_port, smtp_host, smtp_port, smtp_ssl = preset_for(email)
        pw_clean = password.replace(" ", "").lower()
        try:
            ctx = ssl.create_default_context()
            with imaplib.IMAP4_SSL(imap_host, imap_port, ssl_context=ctx, timeout=15) as imap:
                imap.login(email, pw_clean)
                imap.logout()
        except imaplib.IMAP4.error:
            self._bad(
                "جوجل رفضت الكود ده.<br>"
                "تأكد إنك حاطط <b>الكود اللي جوه المربع</b> (16 حرف ظهرت بعد ما ضغطت «إنشاء»)، <b>مش اسم المفتاح</b> اللي انت كتبته.<br>"
                "ولو الصفحة بتقول «الإعداد غير متاح في حسابك»، لازم تفعّل «التحقق بخطوتين» الأول."
            )
            return
        except Exception as exc:
            self._bad(f"تعذّر الاتصال بالبريد للتحقق: {exc}")
            return

        account = {
            "preset": "gmail",
            "email": email,
            "password": pw_clean,
            "imap_host": imap_host,
            "imap_port": imap_port,
            "smtp_host": smtp_host,
            "smtp_port": smtp_port,
            "smtp_ssl": smtp_ssl,
            "enabled": True,
        }
        with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
            json.dump([account], f, ensure_ascii=False, indent=2)
        if api_key:
            with open(KEY_FILE, "w", encoding="utf-8") as f:
                f.write(api_key + "\n")
            try:
                os.chmod(KEY_FILE, 0o600)
            except OSError:
                pass

        self._html(200, SUCCESS)


if __name__ == "__main__":
    print("Setup page: http://127.0.0.1:8765", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
