#!/usr/bin/env python3
"""Conservative Arabic proofreading checker.

أداة مراجعة لغوية عربية محافظة: تُبلِّغ عن مواضع يُشتبه في خطئها
ولا تُغيِّر النص أبدًا. القرار الأخير للمحرِّر دائمًا، لأن كثيرًا من
الصيغ العربية تحتمل أكثر من وجه صحيح.

The checker only *reports* suspected issues with their positions; it
never rewrites the text. The editor keeps the final decision, because
many Arabic forms admit more than one correct reading.

Usage:
    python arabic_proofreading.py FILE [FILE ...]
    python arabic_proofreading.py --json FILE
    cat text.txt | python arabic_proofreading.py -
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass

__version__ = "0.1.0"
__all__ = ["Issue", "check_text", "main"]


@dataclass(frozen=True)
class Issue:
    """One suspected problem, located by line and column (1-based)."""

    line: int
    column: int
    rule: str
    found: str
    suggestion: str


# Common misspellings whose correction is not a matter of style.
# أخطاء إملائية شائعة لا تحتمل وجهًا صحيحًا آخر في هذا السياق.
COMMON_MISSPELLINGS: dict[str, str] = {
    "لاكن": "لكن",
    "هاذا": "هذا",
    "هاذه": "هذه",
    "ذالك": "ذلك",
    "انشاء الله": "إن شاء الله",
    "ان شاء الله": "إن شاء الله",
    "ماشاء الله": "ما شاء الله",
    "باذن الله": "بإذن الله",
    "اللذي": "الذي",
    "اللتي": "التي",
    "هاؤلاء": "هؤلاء",
    "اولائك": "أولئك",
    "إنشاء الله": "إن شاء الله",
}

_ARABIC = r"[\u0600-\u06FF]"
# Punctuation that must hug the preceding word in Arabic typesetting.
_AR_PUNCT = "،؛؟!.:"
# Latin punctuation marks that have Arabic counterparts.
_LATIN_PUNCT = {",": "،", ";": "؛", "?": "؟"}


def _line_col(text: str, offset: int) -> tuple[int, int]:
    line = text.count("\n", 0, offset) + 1
    last_newline = text.rfind("\n", 0, offset)
    return line, offset - last_newline


def _add(issues: list[Issue], text: str, m: re.Match, rule: str,
         suggestion: str, found: str | None = None) -> None:
    line, col = _line_col(text, m.start())
    issues.append(Issue(line, col, rule, found if found is not None else m.group(0), suggestion))


def check_text(text: str) -> list[Issue]:
    """Return every suspected issue in *text*, sorted by position."""
    issues: list[Issue] = []

    # 1. Space before Arabic punctuation: «كلمة ،» -> «كلمة،»
    for m in re.finditer(rf"[ \t]+(?=[{_AR_PUNCT}])", text):
        _add(issues, text, m, "space-before-punctuation",
             "احذف المسافة قبل علامة الترقيم", found="␣")

    # 2. Missing space after punctuation between two words.
    for m in re.finditer(rf"(?<=[{_AR_PUNCT}])(?={_ARABIC})", text):
        _add(issues, text, m, "missing-space-after-punctuation",
             "أضف مسافة بعد علامة الترقيم", found="")

    # 3. Latin punctuation inside Arabic text.
    for m in re.finditer(rf"(?<={_ARABIC})[,;?]", text):
        _add(issues, text, m, "latin-punctuation",
             f"استخدم العلامة العربية «{_LATIN_PUNCT[m.group(0)]}» بدلًا منها")

    # 4. Double spaces (not at line start, where indentation may be meant).
    for m in re.finditer(r"(?<=\S) {2,}(?=\S)", text):
        _add(issues, text, m, "double-space", "مسافة واحدة تكفي", found="␣␣")

    # 5. Tatweel (kashida) runs, usually a typesetting leftover.
    for m in re.finditer(r"ـ{2,}", text):
        _add(issues, text, m, "tatweel", "راجع التطويل؛ غالبًا بقية تنضيد")

    # 6. Common misspellings.
    for wrong, right in COMMON_MISSPELLINGS.items():
        for m in re.finditer(rf"(?<!{_ARABIC}){re.escape(wrong)}(?!{_ARABIC})", text):
            _add(issues, text, m, "common-misspelling", f"الصواب: «{right}»")

    # 7. The same word twice in a row.
    for m in re.finditer(rf"\b({_ARABIC}{{2,}})[ \t]+\1\b", text):
        _add(issues, text, m, "repeated-word", "كلمة مكررة؛ احذف إحداهما إن لم تكن مقصودة")

    # 8. Mixed Western and Arabic-Indic digits in one document.
    if re.search(r"[0-9]", text) and re.search(r"[٠-٩]", text):
        m = re.search(r"[0-9٠-٩]", text)
        if m:
            _add(issues, text, m, "mixed-digits",
                 "اختلاط الأرقام الغربية والمشرقية؛ وحِّد النظام في المستند كله")

    # 9. Unbalanced quotation marks and parentheses, per line.
    for lineno, line_text in enumerate(text.splitlines(), start=1):
        for opening, closing in (("«", "»"), ("(", ")"), ("[", "]")):
            if line_text.count(opening) != line_text.count(closing):
                issues.append(Issue(
                    lineno, 1, "unbalanced-pair",
                    f"{opening}…{closing}",
                    f"عدد «{opening}» لا يساوي عدد «{closing}» في هذا السطر",
                ))

    issues.sort(key=lambda i: (i.line, i.column, i.rule))
    return issues


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Conservative Arabic proofreading checker "
                    "(reports only; never rewrites).")
    parser.add_argument("files", nargs="+", help="UTF-8 text files, or - for stdin")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args(argv)

    report: dict[str, list[dict]] = {}
    total = 0
    for path in args.files:
        issues = check_text(_read(path))
        total += len(issues)
        report[path] = [asdict(i) for i in issues]

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for path, issues in report.items():
            for i in issues:
                print(f"{path}:{i['line']}:{i['column']}: "
                      f"[{i['rule']}] {i['found']!r} — {i['suggestion']}")
        if total == 0:
            print("لا ملاحظات. No issues found.")
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
