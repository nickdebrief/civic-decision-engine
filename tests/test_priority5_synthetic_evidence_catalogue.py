import unittest
from pathlib import Path

from starlette.requests import Request

from api.public_content.synthetic_evidence_catalogue import (
    SYNTHETIC_EVIDENCE_CATALOGUE,
    SYNTHETIC_FRAGMENT_ARITY,
    render_synthetic_example,
    structural_fragments,
)


class PriorityFiveSyntheticEvidenceCatalogueTests(unittest.TestCase):
    def test_every_target_language_has_complete_structural_coverage(self):
        expected = {f"S-{number:02d}" for number in range(1, 28)}
        self.assertEqual(set(SYNTHETIC_FRAGMENT_ARITY), expected)
        for language, entries in SYNTHETIC_EVIDENCE_CATALOGUE.items():
            self.assertEqual(set(entries), expected, language)
            for source_id, arity in SYNTHETIC_FRAGMENT_ARITY.items():
                self.assertEqual(len(structural_fragments(language, source_id)), arity)

    def test_each_render_is_static_and_keeps_required_semantics(self):
        required_sections = (
            "example-purpose-heading", "fictional-situation-heading",
            "record-summary-heading", "materials-heading", "chronology-heading",
            "implementation-heading", "outstanding-heading", "publication-heading",
            "closing-heading",
        )
        for language in SYNTHETIC_EVIDENCE_CATALOGUE:
            page = render_synthetic_example(language)
            self.assertIn(f'<article lang="{language}">', page)
            self.assertEqual(page.count('href="/understanding-the-record"'), 2)
            self.assertNotIn("<script", page.lower())
            self.assertNotIn("<form", page.lower())
            self.assertIn('class="fictional-notice"', page)
            self.assertIn('class="example-panel"', page)
            self.assertIn('class="chronology-entry"', page)
            self.assertIn('a:focus-visible', page)
            for identifier in required_sections:
                self.assertIn(f'id="{identifier}"', page)
                self.assertIn(f'aria-labelledby="{identifier}"', page)

    def test_route_accepts_only_complete_allowlisted_languages(self):
        from api.main import synthetic_evidence_explainer
        for language in ("en", "ga", "fr", "de", "es", "pl", "ro", "uk", "unsupported"):
            scope = {
                "type": "http", "method": "GET", "scheme": "http",
                "path": "/understanding-the-record/synthetic-example",
                "query_string": ("lang=" + language).encode(), "headers": [],
            }
            page = synthetic_evidence_explainer(Request(scope)).body.decode("utf-8")
            expected = language if language in SYNTHETIC_EVIDENCE_CATALOGUE else "en"
            self.assertIn(f'<html lang="{expected}"', page)
            self.assertNotIn("<script", page.lower())
            self.assertNotIn("<form", page.lower())

    def test_understanding_route_carries_only_the_allowlisted_language(self):
        root = Path(__file__).resolve().parent.parent
        script = (root / "api" / "static" / "translations.js").read_text(encoding="utf-8")
        self.assertIn('".fictional-example-link a[href]"', script)
        self.assertIn('href + (lang === "en" ? "" : "?lang=" + encodeURIComponent(lang))', script)


if __name__ == "__main__":
    unittest.main()
