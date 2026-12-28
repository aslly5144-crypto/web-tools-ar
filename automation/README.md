# أتمتة الإيميلات بـ Claude

سكربت واحد يفحص **كل إيميلاتك**، يقرأ رسالة العميل، ويكتب ردًا عربيًا مخصصًا باستخدام **Claude** (Anthropic SDK)، يرسله عبر SMTP، ويسجّل العميل في `marketing/leads-tracker.csv`. لو Claude مش متاح، يرد تلقائيًا بالنص الثابت عشان الأتمتة ما تقفش.

## الإعداد (مرة واحدة)

1. افتح `accounts.json` واكتب بريدك الحقيقي مكان `your-email@gmail.com`، واستبدل `GMAIL_APP_PASSWORD` بـ **App Password** من https://myaccount.google.com/apppasswords (اختر Mail + Windows Computer). أضف أي إيميلات تانية بنفس الطريقة وفعّلها بـ `"enabled": true`.
2. مفتاح Claude: إما حطّه في متغير البيئة `ANTHROPIC_API_KEY`، أو الصقه في ملف `automation/api_key.txt` (مستبعد من GitHub).
3. عدّل `settings.json` باسم نشاطك، السعر، ومدة التسليم (اختياري) — Claude هيستخدمهم في الرد.
4. شغّل `.\run.ps1` (بيتثبّت `anthropic` تلقائيًا)، أو `python email_auto_reply.py --once` للتجربة مرة واحدة.

> `accounts.json`، `api_key.txt` و `state/` في `.gitignore` — بياناتك ما تتنشرش على GitHub.

## توليد منشورات تسويقية بـ Claude

```powershell
python claude_agent.py "توفير وقت أصحاب المشاريع الصغيرة في الفواتير"
```
يطلعلك منشور عربي جاهز للنسخ. بدون مفتاح Claude يطلع تنبيه وتقدر تستخدم `marketing/copy-paste.md`.

## التشغيل الدائم

`.\install-startup.ps1` اتثبّت بالفعل (بدون صلاحيات أدمن): ملف `EmailAutoReply.cmd` في مجلد Startup بيشغّل `run.ps1` مع كل دخول للويندوز، والسكربت بيستنى لحد ما تدخل المفاتيح ويبدأ لوحده.
لو عندك صلاحيات أدمن، تقدر تستخدم `.\install-task.ps1` بداله (Task Scheduler). للإيقاف احذف `EmailAutoReply.cmd` من مجلد Startup أو أغلق نافذة الباورشيل.
