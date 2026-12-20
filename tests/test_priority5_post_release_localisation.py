"""Focused regression guards for the Priority 5 post-release correction."""

import json
import re
import shutil
import subprocess
import tempfile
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

    def test_p5_ia_01_unavailable_preview_has_the_final_accessible_name_binding(self):
        preview = Path("api/public_document_preview.py").read_text(encoding="utf-8")
        renderer = preview[preview.index("def render_public_document_preview"):]
        unavailable = renderer[renderer.index("    except Exception:"):renderer.index("    if is_image_document(item):")]
        self.assertIn('data-cde-p5="p5_preview_action_open_published_document"', unavailable)
        self.assertIn('data-cde-p5-aria="p5_preview_action_open_published_document"', unavailable)
        self.assertIn('data-cde-p5-aria-title="{escape(title)}"', unavailable)
        self.assertIn('title ? p5[key] + ": " + title : p5[key]', self.source)

    def test_p5_ia_02_explicit_selector_replaces_only_language_parameter(self):
        shell = next((candidate for candidate in (shutil.which("jsc"), "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc") if candidate and Path(candidate).is_file()), None)
        if shell is None:
            raise unittest.SkipTest("JavaScriptCore shell unavailable")
        helper = re.search(r'  function replaceExplicitRouteLanguage\(next, supported\) \{.*?\n  \}', self.source, re.S)
        self.assertIsNotNone(helper)
        script = r'''var assigned="";
function URL(href){
  this.searchParams={get:function(key){return key === "lang" ? "uk" : null;},set:function(key,value){this.value=value;}};
  this.toString=function(){return "https://example.test/documents?q=alpha&institution=source&category=report&page=3&lang=" + this.searchParams.value + "#card";};
}
var window={location:{href:"https://example.test/documents?q=alpha&institution=source&category=report&page=3&lang=uk&lang=bad#card",assign:function(value){assigned=value;}}};
__HELPER__
var changed=replaceExplicitRouteLanguage("fr", ["en","ga","fr","de","es","pl","ro","uk"]);
print(JSON.stringify({changed:changed, assigned:assigned}));
'''.replace("__HELPER__", helper.group(0))
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as handle:
            handle.write(script)
            handle.flush()
            result = subprocess.run([shell, handle.name], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        value = json.loads(result.stdout)
        self.assertTrue(value["changed"])
        self.assertEqual(value["assigned"], "https://example.test/documents?q=alpha&institution=source&category=report&page=3&lang=fr#card")

    def test_explicit_route_precedence_is_reapplied_after_history_restore(self):
        self.assertIn('if (window.addEventListener) window.addEventListener("pageshow", localizePublicNavigation);', self.source)


if __name__ == "__main__":
    unittest.main()
