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

Files may be UTF-8 plain text or .docx (Word) documents; for .docx the
paragraph text is extracted with the standard library only, and the
reported line number is the paragraph number.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from dataclasses import asdict, dataclass
from xml.etree import ElementTree

__version__ = "0.2.0"
__all__ = ["Issue", "check_text", "read_document", "main"]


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
    "الى": "إلى",
    "شئ": "شيء",
    "مستشفي": "مستشفى",
    "إمرأة": "امرأة",
    "إسم": "اسم",
    "إبن": "ابن",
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

    # 10. Space just inside quotation marks or parentheses: « كلمة » / ( كلمة )
    for m in re.finditer(r"(?<=[«(\[])[ \t]+|[ \t]+(?=[»)\]])", text):
        _add(issues, text, m, "space-inside-pair",
             "لا مسافة بعد علامة الفتح ولا قبل علامة الإغلاق", found="␣")

    # 11. Opening parenthesis glued to the preceding Arabic word.
    for m in re.finditer(rf"(?<={_ARABIC})(?=\()", text):
        _add(issues, text, m, "missing-space-before-parenthesis",
             "أضف مسافة قبل القوس", found="")

    # 12. Three dots typed out instead of the ellipsis character.
    for m in re.finditer(r"\.{3,}", text):
        _add(issues, text, m, "typed-ellipsis",
             "استخدم علامة الحذف «…» بدل النقاط المتتابعة")

    # 13. A hyphen doing a dash's work between Arabic words.
    for m in re.finditer(rf"(?<={_ARABIC})[ \t]-[ \t](?={_ARABIC})", text):
        _add(issues, text, m, "hyphen-as-dash",
             "الشرطة الطويلة «—» أنسب من الواصلة «-» بين الجمل الاعتراضية")

    issues.sort(key=lambda i: (i.line, i.column, i.rule))
    return issues


_WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def read_document(path: str) -> str:
    """Read a UTF-8 text file or a .docx document as plain text.

    For .docx, paragraphs are joined with newlines, so a reported line
    number is the paragraph number in the document. Footnotes and
    endnotes are appended after the body when present.
    """
    if path == "-":
        return sys.stdin.read()
    if not path.lower().endswith(".docx"):
        with open(path, encoding="utf-8") as fh:
            return fh.read()

    paragraphs: list[str] = []
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        for part in ("word/document.xml", "word/footnotes.xml",
                     "word/endnotes.xml"):
            if part not in names:
                continue
            root = ElementTree.fromstring(archive.read(part))
            for para in root.iter(f"{_WORD_NS}p"):
                text = "".join(node.text or ""
                               for node in para.iter(f"{_WORD_NS}t"))
                if text.strip():
                    paragraphs.append(text)
    return "\n".join(paragraphs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Conservative Arabic proofreading checker "
                    "(reports only; never rewrites).")
    parser.add_argument("files", nargs="+",
                        help="UTF-8 text or .docx files, or - for stdin")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    report: dict[str, list[dict]] = {}
    total = 0
    for path in args.files:
        issues = check_text(read_document(path))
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
