"""Focused regression guards for the Priority 5 post-release correction."""

import unittest
from pathlib import Path


class PriorityFivePostReleaseLocalisationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path("api/static/translations.js").read_text(encoding="utf-8")

    def test_every_supported_language_has_the_corrective_notice_and_preview_catalogue(self):
        for language in ("en", "ga", "fr", "de", "es", "pl", "ro", "uk"):
            with self.subTest(language=language):
                self.assertIn(f"    {language}:[", self.source)
        for key in (
            "p5_documents_governance",
            "p5_publication_notice_prefix",
            "p5_publication_notice_link",
            "p5_preview_unavailable",
            "p5_preview_action_open_published_document",
            "p5_preview_action_open_pdf_document",
            "p5_preview_action_open_email_document",
        ):
            self.assertIn(f'"{key}"', self.source)

    def test_explicit_language_is_route_independent_and_wins_over_stored_preference(self):
        self.assertIn("if (supported.includes(requested)) lang = requested;", self.source)
        self.assertNotIn('window.location.pathname === "/privacy" && supported.includes(requested)', self.source)

    def test_breadcrumbs_have_no_stale_text_guard(self):
        self.assertIn('data-cde-public-i18n="{key}"', Path("api/public_navigation.py").read_text(encoding="utf-8"))
        self.assertNotIn("pageKeys =", self.source)
        self.assertIn('if (list && !list.hasAttribute("lang")) list.lang = originalLang;', self.source)

    def test_source_data_is_explicitly_kept_out_of_corrective_catalogue(self):
        self.assertIn("source document values are not here", self.source)


if __name__ == "__main__":
    unittest.main()
