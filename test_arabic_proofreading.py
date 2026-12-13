"""Tests for arabic_proofreading. Run: python -m unittest -v"""

import os
import tempfile
import unittest
import zipfile

from arabic_proofreading import check_text, read_document


def rules(text: str) -> list[str]:
    return [i.rule for i in check_text(text)]


class TestChecker(unittest.TestCase):
    def test_clean_text_has_no_issues(self):
        self.assertEqual(rules("ذهب الطالب إلى المكتبة، وقرأ كتابًا في النحو."), [])

    def test_space_before_punctuation(self):
        self.assertIn("space-before-punctuation", rules("قرأت الكتاب ، ثم نمت."))

    def test_missing_space_after_punctuation(self):
        self.assertIn("missing-space-after-punctuation", rules("قرأت الكتاب،ثم نمت."))

    def test_latin_punctuation(self):
        self.assertIn("latin-punctuation", rules("هل قرأت الكتاب?"))

    def test_double_space(self):
        self.assertIn("double-space", rules("قرأت  الكتاب."))

    def test_tatweel(self):
        self.assertIn("tatweel", rules("الكتـــاب مفيد."))

    def test_common_misspelling(self):
        issues = check_text("لاكن العلم نافع.")
        self.assertIn("common-misspelling", [i.rule for i in issues])
        self.assertTrue(any("لكن" in i.suggestion for i in issues))

    def test_in_sha_allah(self):
        self.assertIn("common-misspelling", rules("سأحضر انشاء الله."))

    def test_repeated_word(self):
        self.assertIn("repeated-word", rules("العلم العلم نور."))

    def test_mixed_digits(self):
        self.assertIn("mixed-digits", rules("في سنة 2026 وعدد ٣ كتب."))

    def test_unbalanced_quotes(self):
        self.assertIn("unbalanced-pair", rules("قال: «العلم نور."))

    def test_positions_are_one_based(self):
        issues = check_text("سطر سليم.\nلاكن هنا خطأ.")
        misspelling = [i for i in issues if i.rule == "common-misspelling"][0]
        self.assertEqual((misspelling.line, misspelling.column), (2, 1))

    def test_diacritics_are_preserved_and_not_flagged(self):
        # Vocalised text must not be treated as an error.
        self.assertEqual(rules("قَالَ الطَّالِبُ: الْعِلْمُ نُورٌ."), [])

    def test_space_inside_quotes(self):
        self.assertIn("space-inside-pair", rules("قال: « العلم نور »."))

    def test_missing_space_before_parenthesis(self):
        self.assertIn("missing-space-before-parenthesis",
                      rules("العلم(وهو النور) نافع."))

    def test_typed_ellipsis(self):
        self.assertIn("typed-ellipsis", rules("ثم قال... وسكت."))

    def test_hyphen_as_dash(self):
        self.assertIn("hyphen-as-dash", rules("العلم - وهو نور - نافع."))

    def test_wasl_hamza_misspelling(self):
        self.assertIn("common-misspelling", rules("إسم الطالب أحمد."))

    def test_docx_paragraphs_are_read(self):
        document_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/'
            'wordprocessingml/2006/main"><w:body>'
            "<w:p><w:r><w:t>فقرة سليمة.</w:t></w:r></w:p>"
            "<w:p><w:r><w:t>لاكن هنا خطأ.</w:t></w:r></w:p>"
            "</w:body></w:document>"
        )
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as fh:
            path = fh.name
        try:
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("word/document.xml", document_xml)
            text = read_document(path)
        finally:
            os.unlink(path)
        self.assertEqual(text.splitlines(),
                         ["فقرة سليمة.", "لاكن هنا خطأ."])
        issues = check_text(text)
        self.assertEqual(issues[0].line, 2)  # paragraph number


if __name__ == "__main__":
    unittest.main()
