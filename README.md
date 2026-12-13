# Arabic Proofreading Tools — أدوات المراجعة اللغوية العربية

[![tests](https://github.com/Ahmadabohosah/arabic-proofreading-tools/actions/workflows/tests.yml/badge.svg)](https://github.com/Ahmadabohosah/arabic-proofreading-tools/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

أداة مفتوحة المصدر للمراجعة اللغوية العربية **المحافظة**: تُبلِّغ عن
مواضع يُشتبه في خطئها مع رقم السطر والعمود، و**لا تُغيِّر النص أبدًا**.
القرار الأخير للمحرِّر دائمًا، لأن كثيرًا من الصيغ العربية تحتمل أكثر
من وجه صحيح، ولأن التشكيل القائم في النص محميّ لا يُمسّ.

A conservative Arabic proofreading checker. It *reports* suspected
issues with line/column positions and never rewrites the text. The
editor keeps the final decision: many Arabic forms admit more than one
correct reading, and existing diacritics (tashkeel) are protected.

## ما الذي ترصده الأداة؟ / What it checks

- مسافة قبل علامة الترقيم، أو غياب مسافة بعدها
- علامات ترقيم لاتينية (`, ; ?`) داخل نص عربي
- المسافات المضاعفة وبقايا التطويل (الكشيدة)
- أخطاء إملائية شائعة لا تحتمل وجهًا آخر: «لاكن»، «هاذا»، «انشاء الله»…
- الكلمة المكررة مرتين متتاليتين
- اختلاط الأرقام الغربية (0123) والمشرقية (٠١٢٣) في مستند واحد
- عدم توازن علامات التنصيص والأقواس «» () []، والمسافة داخلها
- غياب مسافة قبل القوس، والنقاط المتتابعة بدل علامة الحذف «…»،
  والواصلة «-» بدل الشرطة الطويلة «—»

## الاستعمال / Usage

يتطلب Python 3.10 أو أحدث، بلا أي مكتبات خارجية.

```bash
python arabic_proofreading.py chapter1.txt
python arabic_proofreading.py book.docx
python arabic_proofreading.py --json chapter1.txt chapter2.docx
cat text.txt | python arabic_proofreading.py -
```

ملفات Word ‏(.docx) مدعومة مباشرة، بما فيها الحواشي، ورقم السطر في
التقرير هو رقم الفقرة في المستند. سجل التغييرات في
[CHANGELOG.md](CHANGELOG.md)، ودليل المساهمة في
[CONTRIBUTING.md](CONTRIBUTING.md).

مثال على المخرجات:

```text
chapter1.txt:4:12: [common-misspelling] 'لاكن' — الصواب: «لكن»
chapter1.txt:9:30: [space-before-punctuation] '␣' — احذف المسافة قبل علامة الترقيم
```

رمز الخروج `1` إذا وُجدت ملاحظات، و`0` إذا خلا النص منها، فيصلح
لدمجه في خطوات النشر الآلية.

## الاختبارات / Tests

```bash
python -m unittest -v
```

## المبدأ / Design principle

المراجعة اللغوية الرصينة تتدخل بأقل قدر ممكن: تُصحِّح الخطأ البيِّن،
وتحفظ التنويعات اللغوية المشروعة، ولا تحذف كلمة ولا تستبدل مرادفًا ولا
تعيد ترتيبًا من عندها. هذه الأداة تطبيق آلي لذلك المبدأ: تنبيه فقط،
والحكم للمحرِّر.

Sound proofreading intervenes as little as possible: it corrects the
demonstrable error, preserves legitimate variation, and never deletes,
substitutes, or rearranges on its own authority. This tool is that
principle in code — it flags, the editor decides.

## المساهمة / Contributing

الإبلاغ عن خطأ إملائي شائع جديد، أو قاعدة ترقيم موثقة، مرحَّب به عبر
Issues وPull Requests. يُشترط أن تكون القاعدة غير خلافية لغويًا؛
المواضع المحتملة لوجهين لا تُضاف.

## الترخيص / License

MIT — انظر [LICENSE](LICENSE).

## المشرف / Maintainer

Ahmed Abohosah (أحمد أبوحوسة) — باحث في اللغة العربية وصناعة المعاجم
وتنضيد الكتب العلمية.
