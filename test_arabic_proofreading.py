"""Tests for arabic_proofreading. Run: python -m unittest -v"""

import unittest

from arabic_proofreading import check_text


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


if __name__ == "__main__":
    unittest.main()
