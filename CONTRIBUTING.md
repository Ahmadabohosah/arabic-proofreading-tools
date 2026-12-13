# المساهمة / Contributing

مرحبًا بك. هذه الأداة محافظة بطبيعتها: تُبلِّغ ولا تُغيِّر، والحكم
الأخير للمحرِّر.

## ما نرحّب به

- خطأ إملائي شائع جديد لا يحتمل وجهًا صحيحًا آخر، مع مثال.
- قاعدة ترقيم أو تنضيد موثقة من مرجع معتمد.
- إصلاح خطأ في الأداة نفسها، مع اختبار يثبته.

## ما لا نضيفه

- مواضع تحتمل وجهين صحيحين لغويًا؛ التنبيه عليها إزعاج لا مراجعة.
- أي تغيير تلقائي للنص؛ الأداة تقرير فقط، وهذا مبدأ لا خيار.

## قبل إرسال طلب الدمج

```bash
python -m unittest -v
```

يجب أن تنجح الاختبارات كلها، وأن يصاحب كل قاعدة جديدة اختبار لها.

---

Contributions are welcome: a new unambiguous common misspelling, a
documented punctuation/typesetting rule, or a bug fix with a test.
Forms that admit two correct readings are deliberately not flagged,
and the tool never rewrites text — it only reports.
