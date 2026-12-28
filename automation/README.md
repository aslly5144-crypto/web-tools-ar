# أتمتة الرد على الإيميلات

سكربت واحد يفحص **كل إيميلاتك** ويرد تلقائيًا على أي رسالة جديدة بنص عربي جاهز، ويسجّل المرسل في `marketing/leads-tracker.csv`.

## الإعداد (مرة واحدة)

1. انسخ `accounts.example.json` إلى `accounts.json`.
2. لكل إيميل، أضف كائنًا inside المصفوفة:
   - Gmail: استخدم **App Password** (من Google Account → Security → 2-Step Verification → App passwords)، مش الباسورد العادي.
   - Outlook / Yahoo / Zoho: نفس الفكرة (App Password إن وُجد).
   - `preset` يقبل: `gmail`, `outlook`, `yahoo`, `zoho` (أو اكتب الـ hosts بنفسك).
3. عدّل `settings.json` باسم نشاطك ورقم الواتساب.
4. شغّل: `.\run.ps1` (أو `python email_auto_reply.py --once` للتجربة مرة واحدة).

> `accounts.json` و `state/` في `.gitignore` — بياناتك ما تتنشرش على GitHub.

## إيقاف التشغيل
اضغط `Ctrl+C`. للتشغيل الدائم، شغّله عبر Task Scheduler أو سيرفر VPS.
