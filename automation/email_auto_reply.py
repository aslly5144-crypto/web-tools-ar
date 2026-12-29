#!/usr/bin/env python3
"""Claude-powered auto-responder for multiple email accounts.

Polls IMAP inboxes for new messages, drafts a tailored Arabic reply with Claude
(falls back to a static template), sends it via SMTP, and logs every inquiry as
a lead. Credentials stay in accounts.json / environment (gitignored).
"""

import csv
import importlib.util
import imaplib
import json
import os
import re
import smtplib
import ssl
import sys
import time
from datetime import datetime
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.utils import parseaddr

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
SETTINGS_FILE = os.path.join(BASE, "settings.json")
ACCOUNTS_FILE = os.path.join(BASE, "accounts.json")
STATE_DIR = os.path.join(BASE, "state")
LEADS_FILE = os.path.join(ROOT, "marketing", "leads-tracker.csv")

PRESETS = {
    "gmail":   {"imap_host": "imap.gmail.com",        "imap_port": 993, "smtp_host": "smtp.gmail.com",        "smtp_port": 465, "smtp_ssl": True},
    "outlook": {"imap_host": "outlook.office365.com", "imap_port": 993, "smtp_host": "smtp.office365.com",    "smtp_port": 587, "smtp_ssl": False},
    "yahoo":   {"imap_host": "imap.mail.yahoo.com",   "imap_port": 993, "smtp_host": "smtp.mail.yahoo.com",   "smtp_port": 465, "smtp_ssl": True},
    "zoho":    {"imap_host": "imap.zoho.com",         "imap_port": 993, "smtp_host": "smtp.zoho.com",         "smtp_port": 465, "smtp_ssl": True},
}


def log(msg):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def load_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def decode_str(value):
    if not value:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return str(value)


def load_claude_agent():
    path = os.path.join(BASE, "claude_agent.py")
    if not os.path.exists(path):
        return None
    spec = importlib.util.spec_from_file_location("claude_agent", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def body_text(parsed):
    try:
        plain = parsed.get_body(preferencelist=("plain",))
        if plain is None:
            return ""
        content = plain.get_content()
        if isinstance(content, bytes):
            content = content.decode(plain.get_content_charset() or "utf-8", errors="replace")
        return re.sub(r"\n{3,}", "\n\n", content).strip()[:2500]
    except Exception:
        return ""


def is_auto_message(sender, subject):
    blob = f"{sender} {subject}".lower()
    markers = [
        "auto-reply", "automatic reply", "out of office", "mail delivery",
        "undelivered", "delivery status", "no-reply", "noreply", "donotreply",
        "إرسال تلقائي", "رد تلقائي", "خارج المكتب",
    ]
    return any(m in blob for m in markers)


def build_reply(settings):
    biz = settings.get("business_name") or "استوديو الأفق"
    wa = settings.get("whatsapp") or "201552620088"
    demo = settings.get("demo_url") or "https://aslly5144-crypto.github.io/web-tools-ar/"
    return (
        f"أهلًا بك في {biz} 👋\n\n"
        "شكرًا لتواصلك. أقدر أجهز لك نسخة مخصصة من مولد الفواتير / عروض الأسعار "
        "باسم نشاطك وشعارك وألوانك، جاهزة للطباعة PDF.\n\n"
        "جرّب النموذج هنا:\n"
        f"{demo}\n\n"
        "عشان أبدأ، ابعتلي:\n"
        "1) اسم النشاط\n"
        "2) اللوجو (لو موجود)\n"
        "3) بيانات التواصل اللي تحب تظهر\n"
        "4) الألوان المفضلة\n\n"
        f"أو تواصل معايا مباشرة على واتساب: https://wa.me/{wa}\n\n"
        "مع التحيات،\n"
        f"{biz}"
    )


def send_reply(account, to_addr, subject, body):
    smtp_ssl = bool(account.get("smtp_ssl", True))
    smtp_port = int(account.get("smtp_port", 465 if smtp_ssl else 587))
    host = account["smtp_host"]
    context = ssl.create_default_context()

    msg = EmailMessage()
    msg["From"] = account["email"]
    msg["To"] = to_addr
    msg["Subject"] = f"رد على: {subject}" if subject else "رد على رسالتك"
    msg.set_content(body)

    if smtp_ssl:
        with smtplib.SMTP_SSL(host, smtp_port, context=context, timeout=30) as smtp:
            smtp.login(account["email"], account["password"])
            smtp.send_message(msg)
    else:
        with smtplib.SMTP(host, smtp_port, timeout=30) as smtp:
            smtp.ehlo()
            smtp.starttls(context=context)
            smtp.ehlo()
            smtp.login(account["email"], account["password"])
            smtp.send_message(msg)


def log_lead(name, email_addr, subject):
    os.makedirs(os.path.dirname(LEADS_FILE), exist_ok=True)
    exists = os.path.exists(LEADS_FILE) and os.path.getsize(LEADS_FILE) > 0
    with open(LEADS_FILE, "a", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(["الاسم", "المنصة", "رابط/رقم", "التاريخ", "الحالة", "ملاحظة"])
        writer.writerow([
            name or "-",
            "Email",
            email_addr,
            datetime.now().strftime("%Y-%m-%d"),
            "جديد",
            (subject or "")[:120],
        ])


def poll_account(account, settings, reply_body, claude_agent=None):
    email_addr = account["email"]
    state_file = os.path.join(STATE_DIR, f"processed_{re.sub(r'[^a-zA-Z0-9_.-]', '_', email_addr)}.json")
    processed = set(load_json(state_file, []))

    context = ssl.create_default_context()
    with imaplib.IMAP4_SSL(account["imap_host"], int(account.get("imap_port", 993)), ssl_context=context) as imap:
        imap.login(email_addr, account["password"])
        imap.select("INBOX")
        status, data = imap.search(None, "UNSEEN")
        if status != "OK":
            log(f"{email_addr}: فشل قراءة البريد")
            return 0

        handled = 0
        for uid in (data[0] or b"").split():
            uid = uid.decode()
            if uid in processed:
                continue
            status, msg_data = imap.fetch(uid, "(BODY.PEEK[])")
            if status != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                continue
            raw = msg_data[0][1]
            from email import message_from_bytes
            parsed = message_from_bytes(raw)
            sender_raw = decode_str(parsed.get("From"))
            name, addr = parseaddr(sender_raw)
            subject = decode_str(parsed.get("Subject"))

            if not addr or addr.lower() == email_addr.lower() or is_auto_message(sender_raw, subject):
                processed.add(uid)
                continue

            try:
                incoming = body_text(parsed)
                personalized = reply_body
                if claude_agent is not None and has_claude_key():
                    personalized, _ = claude_agent.generate_reply(
                        name, addr, subject, incoming, reply_body, settings
                    )
                send_reply(account, addr, subject, personalized)
                log_lead(name, addr, subject)
                processed.add(uid)
                handled += 1
                log(f"{email_addr}: ردّ تلقائي على {addr} ({subject[:50]})")
            except Exception as exc:
                log(f"{email_addr}: فشل الإرسال إلى {addr}: {exc}")

        save_json(state_file, sorted(processed))
        imap.close()
    return handled


def active_accounts():
    accounts = load_json(ACCOUNTS_FILE, [])
    return [
        a for a in accounts
        if a.get("enabled", True) and a.get("email") and a.get("password")
        and "APP_PASSWORD" not in a["password"].upper()
    ]


def has_claude_key():
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return True
    key_file = os.path.join(BASE, "api_key.txt")
    return os.path.exists(key_file) and bool(open(key_file, "r", encoding="utf-8").read().strip())


def main():
    once = "--once" in sys.argv
    settings = load_json(SETTINGS_FILE, {})
    accounts = active_accounts()

    if once and not accounts:
        log("لا توجد حسابات جاهزة بعد. افتح accounts.json واستبدل كلمة APP_PASSWORD بـ App Password الحقيقي.")
        return 1

    while not accounts:
        log("في انتظار App Password في accounts.json (أو افتح http://127.0.0.1:8765) ... فحص كل 10 ثواني")
        time.sleep(10)
        accounts = active_accounts()

    reply_body = build_reply(settings)
    claude_agent = load_claude_agent()
    poll_seconds = int(settings.get("poll_seconds", 60))
    has_key = has_claude_key()
    mode_label = "Claude" if (claude_agent and has_key) else "الرد الثابت المجاني"
    log(f"شغّال على {len(accounts)} حساب/حسابات | فحص كل {poll_seconds} ثانية | الوضع: {mode_label}")

    while True:
        fresh = active_accounts()
        if fresh:
            accounts = fresh
            settings = load_json(SETTINGS_FILE, settings)
            reply_body = build_reply(settings)
            poll_seconds = int(settings.get("poll_seconds", 60))
        for account in accounts:
            try:
                poll_account(account, settings, reply_body, claude_agent)
            except Exception as exc:
                log(f"{account.get('email')}: خطأ في الفحص: {exc}")
        if once:
            log("انتهت التجربة (--once)")
            return 0
        time.sleep(poll_seconds)


if __name__ == "__main__":
    sys.exit(main() or 0)
