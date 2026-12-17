import asyncio
import unittest
from pathlib import Path

from tests.test_admin_session import install_fastapi_stubs
from tests import test_public_archive_explorer as archive_fixture

install_fastapi_stubs()

from api.public_navigation import public_primary_navigation, public_publication_notice
from api.routes import documents, records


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
        self.assertIn('href="/understanding-the-record">Learn how to read the record.</a>', notice)

    def test_records_guidance_matches_existing_search_and_filters(self):
        content = asyncio.run(records.records_index()).content
        self.assertIn("Search published public records by reference, type, institution, trajectory or condition.", content)
        self.assertIn("Open a record to examine its stated source, context and limitations.", content)
        self.assertIn('href="/documents">Browse published documents</a>', content)
        self.assertIn('aria-label="Primary public navigation"', content)
        self.assertIn('action="/records"', content)
        self.assertIn('name="search"', content)
        self.assertIn("Trajectory", content)
        self.assertIn("Record type", content)
        self.assertIn("Institution type", content)

    def test_rendered_public_routes_expose_the_approved_semantic_hierarchy(self):
        records_content = asyncio.run(records.records_index()).content
        self.assertIn('<main class="document" aria-labelledby="records-index-heading">', records_content)
        self.assertEqual(records_content.count('<h1 '), 1)
        self.assertIn('<h1 class="doc-title" id="records-index-heading"', records_content)
        self.assertLess(records_content.index('<main class="document"'), records_content.index('<h1 class="doc-title"'))

        documents_content = documents.public_document_library().content
        self.assertIn('<body><main>', documents_content)
        self.assertEqual(documents_content.count('<h1 '), 1)
        self.assertIn('Public Document Library</h1>', documents_content)

        landing_content = Path("api/static/index.html").read_text(encoding="utf-8")
        landing_main = landing_content.split('<main class="landing-application">', 1)[1].split('</main>', 1)[0]
        self.assertEqual(landing_main.count('<h1 '), 1)
        self.assertIn('<section class="start-here"', landing_main)

    def test_documents_guidance_matches_existing_search_and_filters(self):
        content = documents.public_document_library().content
        self.assertIn("Search or filter documents that have been explicitly marked as Published.", content)
        self.assertIn("Read each document’s description, source and publication context; publication does not certify truth, legal status or external validation.", content)
        self.assertIn('href="/records">Browse published records</a>', content)
        self.assertIn('action="/documents"', content)
        for name in ("q", "institution", "category", "publication_year"):
            self.assertIn(f'name="{name}"', content)


if __name__ == "__main__":
    unittest.main()
