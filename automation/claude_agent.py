#!/usr/bin/env python3
"""Claude-powered replies and marketing posts for the automation layer.

Uses the official Anthropic Python SDK (`anthropic`) and resolves
ANTHROPIC_API_KEY from the environment. Never hardcodes a key.
Falls back to static Arabic templates when Claude is unavailable so the
auto-responder keeps working without interruption.
"""

import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE, "settings.json")
DEFAULT_MODEL = "claude-opus-5-6"


def log(msg):
    from datetime import datetime
    print(f"[Claude {datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def load_settings():
    if not os.path.exists(SETTINGS_FILE):
        return {}
    with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def ensure_api_key():
    """Read an optional local api_key.txt (gitignored) into the environment."""
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return
    key_file = os.path.join(BASE, "api_key.txt")
    if os.path.exists(key_file):
        with open(key_file, "r", encoding="utf-8") as f:
            key = f.read().strip()
        if key:
            os.environ["ANTHROPIC_API_KEY"] = key


def client_or_none():
    ensure_api_key()
    if not os.environ.get("ANTHROPIC_API_KEY") and not os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        log("ANTHROPIC_API_KEY غير مضبوط — هيُستخدم الرد الثابت.")
        return None, False
    try:
        import anthropic
    except ImportError:
        log("مكتبة anthropic غير مثبتة — شغّل: pip install -r requirements.txt")
        return None, False
    return anthropic.Anthropic(timeout=30.0), True


def extract_text(response):
    return "\n".join(
        block.text for block in response.content if getattr(block, "type", "") == "text"
    ).strip()


def generate_reply(sender_name, sender_addr, subject, incoming_body, fallback_reply, settings=None):
    """Draft a tailored Arabic sales reply to an incoming email using Claude."""
    settings = settings if settings is not None else load_settings()
    client, ready = client_or_none()
    if not ready:
        return fallback_reply, False

    biz = settings.get("business_name") or "استوديو الأفق"
    wa = settings.get("whatsapp") or "201552620088"
    demo = settings.get("demo_url") or "https://aslly5144-crypto.github.io/web-tools-ar/"
    price = settings.get("custom_price") or ""
    delivery = settings.get("delivery_time") or ""
    model = settings.get("claude_model") or DEFAULT_MODEL

    system = (
        f"أنت مساعد مبيعات بالعربية المصرية البسيطة لصالح «{biz}». "
        "المنتج: نسخة مخصصة من مولد فواتير وعروض أسعار عربي (الاسم، اللوجو، الألوان، بيانات النشاط، جاهز للطباعة PDF).\n"
        f"الديمو: {demo}\n"
        f"واتساب: https://wa.me/{wa}\n"
        + (f"السعر: {price}\n" if price else "")
        + (f"مدة التسليم: {delivery}\n" if delivery else "")
        + "اكتب ردًا قصيرًا وودودًا (4 إلى 8 أسطر) يرد على رسالة العميل تحديدًا، "
        "ويذكر الديمو ويطلب البيانات الأربعة المطلوبة لل تخصيص: اسم النشاط، اللوجو، بيانات التواصل، الألوان. "
        "لا تخترع أسعارًا أو وعودًا غير مذكورة أعلاه. لا تستخدم عبارات تسويقية مبتذلة. "
        "الرد النهائي يجب أن يكون نص الرسالة فقط بدون شرح أو عناوين."
    )
    user = (
        f"الاسم: {sender_name or '-'}\n"
        f"البريد: {sender_addr}\n"
        f"الموضوع: {subject or '-'}\n"
        f"نص الرسالة:\n{(incoming_body or '')[:2500]}"
    )

    try:
        response = client.messages.create(
            model=model,
            max_tokens=700,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = extract_text(response)
        if text:
            log(f"رد مخصص من Claude ({model}) إلى {sender_addr}")
            return text, True
    except Exception as exc:
        log(f"تعذّر استدعاء Claude ({exc}) — هيُستخدم الرد الثابت.")

    return fallback_reply, False


def generate_post(angle, settings=None):
    """Generate a fresh Arabic promotional post for one marketing angle."""
    settings = settings if settings is not None else load_settings()
    client, ready = client_or_none()
    if not ready:
        return None

    biz = settings.get("business_name") or "استوديو الأفق"
    wa = settings.get("whatsapp") or "201552620088"
    demo = settings.get("demo_url") or "https://aslly5144-crypto.github.io/web-tools-ar/"
    model = settings.get("claude_model") or DEFAULT_MODEL

    system = (
        f"أنت كاتب محتوى عربي لمصلحة «{biz}». تكتب منشورًا قصيرًا لمجموعات الفريلانسرز وأصحاب المشاريع الصغيرة "
        "يعرض مولد فواتير وعروض أسعار عربي قابل للتخصيص باسم النشاط واللوجو والألوان، مع معاينة مباشرة وطباعة PDF.\n"
        f"الرابط: {demo}\nواتساب: https://wa.me/{wa}\n"
        "اكتب 5 إلى 8 أسطر بالعربية المصرية البسيطة، بلا مبالغة ولا وعود بالدخل، "
        "مع دعوة واضحة لتجربة الديمو أو طلب نسخة مخصصة. نص المنشور فقط."
    )
    try:
        response = client.messages.create(
            model=model,
            max_tokens=600,
            system=system,
            messages=[{"role": "user", "content": f"زاوية المنشور: {angle}"}],
        )
        text = extract_text(response)
        if text:
            log(f"تم توليد منشور من Claude ({model})")
            return text
    except Exception as exc:
        log(f"تعذّر توليد المنشور ({exc})")
    return None


if __name__ == "__main__":
    angle = " ".join(sys.argv[1:]) or "توفير وقت أصحاب المشاريع الصغيرة في إصدار الفواتير"
    post = generate_post(angle)
    if post:
        print("\n" + post)
    else:
        log("افتح marketing/copy-paste.md لنسخ النصوص الجاهزة.")
