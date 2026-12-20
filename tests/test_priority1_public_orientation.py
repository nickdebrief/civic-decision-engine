import asyncio
import unittest
from html.parser import HTMLParser
from pathlib import Path

from tests.test_admin_session import install_fastapi_stubs
from tests import test_public_archive_explorer as archive_fixture

install_fastapi_stubs()

from api.public_navigation import public_primary_navigation, public_publication_notice
from api.routes import documents, records


class _PublicationNoticeParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.link_attributes = None
        self.link_text = []
        self._inside_link = False

    def handle_starttag(self, tag, attrs):
        if tag == "a" and self.link_attributes is None:
            self.link_attributes = dict(attrs)
            self._inside_link = True

    def handle_endtag(self, tag):
        if tag == "a":
            self._inside_link = False

    def handle_data(self, data):
        if self._inside_link:
            self.link_text.append(data)


def _publication_notice_link(markup: str) -> tuple[dict[str, str], str]:
    parser = _PublicationNoticeParser()
    parser.feed(markup)
    if parser.link_attributes is None:
        raise AssertionError("publication_notice_link_missing")
    return parser.link_attributes, "".join(parser.link_text).strip()


class PriorityOnePublicOrientationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = archive_fixture.PublicArchiveExplorerTests(
            methodName="test_landing_displays_counts_and_public_object_types"
        )
        self.fixture.setUp()

    def tearDown(self):
        self.fixture.tearDown()

    def test_landing_start_here_preserves_approved_entry_points(self):
        content = Path("api/static/index.html").read_text(encoding="utf-8")
        self.assertIn('<section class="start-here"', content)
        self.assertIn("Civic Decision Engine helps make records, institutional responses and decisions easier to examine. It does not decide what is true or resolve a case.", content)
        self.assertIn('href="/understanding-the-record">Understand the record — Learn how CDE distinguishes evidence, allegations, institutional positions, determinations, action and what remains unresolved.</a>', content)
        self.assertIn('href="/archive">Explore published material</a>', content)
        self.assertIn('href="/records">records</a>', content)
        self.assertIn('href="/documents">documents</a>', content)
        self.assertIn('href="#inputPanel">Enter a case — Use the guided form to create a structured record for your own review. A structured record is not a determination.</a>', content)
        self.assertLess(content.index('class="start-here"'), content.index('id="inputPanel"'))
        self.assertIn('aria-labelledby="start-here-heading" lang="en"', content)
        self.assertIn('.start-here-links a:focus-visible', content)
        self.assertIn('.start-here-links { grid-template-columns: 1fr; }', content)
        self.assertNotIn('data-i18n="start_here', content)

    def test_shared_navigation_prioritises_understanding_without_changing_destinations(self):
        navigation = public_primary_navigation(active="records")
        links = navigation.split('<nav class="public-primary-navigation"', 1)[1].split('</nav>', 1)[0]
        self.assertLess(links.index('href="/understanding-the-record"'), links.index('href="/"'))
        for href in ("/", "/archive", "/traceability", "/records", "/documents", "/transmissions", "/associations", "/collections"):
            self.assertIn(f'href="{href}"', links)
        self.assertIn('href="/records" aria-current="page"', links)

    def test_publication_notice_preserves_publication_boundary(self):
        notice = public_publication_notice()
        self.assertIn("Publication makes material publicly available under the applicable arrangements.", notice)
        self.assertIn("does not by itself establish that a claim is true", notice)
        attributes, text = _publication_notice_link(notice)
        self.assertEqual(attributes.get("href"), "/understanding-the-record")
        self.assertEqual(text, "Learn how to read the record.")
        self.assertEqual(attributes.get("data-cde-p5"), "p5_publication_notice_link")
        self.assertIn('data-cde-p5="p5_publication_notice_prefix"', notice)
        self.assertIn('data-cde-p5="p5_publication_notice_link"', notice)

        # This confirms the structural assertion continues to reject a broken
        # canonical destination rather than merely accepting new attributes.
        broken_attributes, _ = _publication_notice_link(
            notice.replace('/understanding-the-record', '/incorrect-target', 1)
        )
        self.assertNotEqual(broken_attributes.get("href"), "/understanding-the-record")

    def test_records_controlled_vocabulary_matches_approved_search_and_filters(self):
        content = asyncio.run(records.records_index()).content
        self.assertIn("Find published records</h2>", content)
        self.assertIn("Search looks for words in the public record and its recorded details. Use the filters to narrow published records by recorded trajectory, record type or institution category.", content)
        self.assertIn("Institution categories are derived from structured record references and do not necessarily identify the institution named in a record.", content)
        self.assertIn("Browsing labels help you find material. They do not change the record, decide what is true, or add meaning beyond the published record.", content)
        self.assertIn('href="/documents">Browse published documents</a>', content)
        self.assertIn('aria-label="Primary public navigation"', content)
        self.assertIn('action="/records"', content)
        self.assertIn('name="search"', content)
        self.assertIn('placeholder="Search public record text, reference, record type, institution, trajectory or condition"', content)
        self.assertIn('aria-label="Search published records"', content)
        self.assertIn("Recorded trajectory", content)
        self.assertIn("Record type", content)
        self.assertIn("Institution category", content)
        self.assertIn("Recorded conditions", content)
        self.assertIn("Exported on", content)
        self.assertNotIn('data-cde-public-placeholder="ui_records_search_hint"', content)

    def test_records_active_summary_distinguishes_search_and_filters(self):
        search_only = asyncio.run(records.records_index(search="delay")).content
        filters_only = asyncio.run(records.records_index(record_type="complaint")).content
        combined = asyncio.run(
            records.records_index(search="delay", record_type="complaint")
        ).content
        self.assertIn("Search applied —", search_only)
        self.assertIn("Filters applied —", filters_only)
        self.assertIn("Search and filters applied —", combined)
        self.assertIn('name="record_type" value="complaint"', combined)

    def test_records_expose_one_labelled_narrow_view_representation(self):
        content = asyncio.run(records.records_index()).content
        self.assertIn('<section class="records-cards" aria-label="Published records" lang="en">', content)
        self.assertIn('class="record-card-fields"', content)
        for label in (
            'Record type',
            'Institution category',
            'Recorded trajectory',
            'Recorded conditions',
            'Exported on',
        ):
            self.assertIn(f'<dt lang="en">{label}</dt>', content)
        self.assertIn('.records-cards { display: none; }', content)
        self.assertIn('.records-table { display: none; }', content)
        self.assertIn('@media (max-width: 380px)', content)

    def test_landing_focus_visible_covers_language_and_form_controls(self):
        content = Path("api/static/index.html").read_text(encoding="utf-8")
        for selector in (
            '.lang-btn:focus-visible',
            'textarea:focus-visible',
            'input:focus-visible',
            'select:focus-visible',
            'button:focus-visible',
        ):
            self.assertIn(selector, content)
        self.assertIn('outline: 3px solid #fff;', content)
        self.assertIn('outline-offset: 3px;', content)

    def test_records_discovery_muted_text_uses_aa_contrast_colour(self):
        content = asyncio.run(records.records_index()).content
        self.assertIn('letter-spacing: 0.1em;\n      color: #555;', content)
        self.assertIn('font-size: 0.72rem;\n      color: #555;', content)
        self.assertNotIn('font-size: 0.65rem;\n      text-transform: uppercase;\n      letter-spacing: 0.08em;\n      color: #888;', content)

    def test_rendered_public_routes_expose_the_approved_semantic_hierarchy(self):
        records_content = asyncio.run(records.records_index()).content
        self.assertIn('<main class="document" aria-labelledby="records-index-heading">', records_content)
        self.assertEqual(records_content.count('<h1 '), 1)
        self.assertIn('<h1 class="doc-title" id="records-index-heading"', records_content)
        self.assertLess(records_content.index('<main class="document"'), records_content.index('<h1 class="doc-title"'))

        documents_content = documents.public_document_library().content
        self.assertIn('<body><style>', documents_content)
        self.assertIn('<main aria-labelledby="documents-library-heading">', documents_content)
        self.assertEqual(documents_content.count('<h1 '), 1)
        self.assertIn('<h1 id="documents-library-heading"', documents_content)
        self.assertIn('Public Document Library</h1>', documents_content)

        landing_content = Path("api/static/index.html").read_text(encoding="utf-8")
        landing_main = landing_content.split('<main class="landing-application">', 1)[1].split('</main>', 1)[0]
        self.assertEqual(landing_main.count('<h1 '), 1)
        self.assertIn('<section class="start-here"', landing_main)

    def test_documents_controlled_vocabulary_matches_approved_search_and_filters(self):
        content = documents.public_document_library().content
        self.assertIn("Find published documents</h2>", content)
        self.assertIn("Search looks for words in published document text and recorded details. Use the filters to narrow results by institution or source, document category and publication year.", content)
        self.assertIn("Document categories and sources help you browse. Publication makes a document publicly available; it does not certify truth, legal status or external validation.", content)
        self.assertIn('href="/records">Browse published records</a>', content)
        self.assertIn('action="/documents"', content)
        for name in ("q", "institution", "category", "publication_year"):
            self.assertIn(f'name="{name}"', content)
        self.assertIn('placeholder="Search published document text, title, source, category or reference"', content)
        self.assertIn('aria-label="Search published documents"', content)
        self.assertIn('aria-label="Filter by institution or source"', content)
        self.assertIn('aria-label="Filter by document category"', content)
        self.assertIn('>All institutions or sources</option>', content)
        self.assertIn('>All document categories</option>', content)
        self.assertNotIn('data-cde-public-placeholder="ui_documents_search_hint"', content)
        self.assertIn('data-cde-p5="p5_documents_governance"', content)
        self.assertIn('data-cde-public-i18n="ui_institution_source"', content)
        self.assertIn('data-cde-public-i18n="ui_category"', content)

    def test_documents_breadcrumbs_are_declaratively_bound_for_each_switch(self):
        content = documents.public_document_library().content
        self.assertIn('data-cde-public-i18n="ui_nav_home">Home</a>', content)
        self.assertIn('data-cde-public-i18n="ui_nav_archive">Archive</a>', content)
        self.assertIn('data-cde-public-i18n="ui_published_documents_region">Published Documents</span>', content)

    def test_documents_active_summary_preserves_supplied_query_values(self):
        content = documents.public_document_library(
            q="Published",
            institution="Woodstock",
            category="Spreadsheet",
            publication_year="2026",
        ).content
        self.assertIn('Search and filters applied — Search: “Published”', content)
        self.assertIn('Institution or source: Woodstock', content)
        self.assertIn('Document category: Spreadsheet', content)
        self.assertIn('Publication year: 2026', content)
        self.assertIn('value="Woodstock" selected', content)
        self.assertIn('value="Spreadsheet" selected', content)
        self.assertIn('value="2026" selected', content)


if __name__ == "__main__":
    unittest.main()
