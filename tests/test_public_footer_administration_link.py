import os
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.test_admin_session import FakeRequest, install_fastapi_stubs

install_fastapi_stubs()

from api.routes import admin_session


PUBLIC_INDEX = Path("api/static/index.html")


class PublicFooterAdministrationLinkTests(unittest.TestCase):
    @staticmethod
    def public_index_html():
        return PUBLIC_INDEX.read_text(encoding="utf-8")

    def test_public_footer_contains_discreet_administration_link(self):
        content = self.public_index_html()
        self.assertIn('<div class="public-footer__identity">', content)
        identity_block = content.split('<div class="public-footer__identity">', 1)[1].split("</div>", 1)[0]
        self.assertIn('<span class="public-footer-identity">Civic Decision Engine</span>', identity_block)
        self.assertRegex(identity_block, r'<p class="public-footer-tagline"[^>]*>Independent &middot; Transparent &middot; Traceable</p>')
        self.assertIn('<p class="public-footer-version">Platform version v13.0</p>', identity_block)
        self.assertRegex(content, r'<a\b(?=[^>]*class="public-footer-link")(?=[^>]*href="/admin")(?=[^>]*target="_blank")(?=[^>]*rel="noopener noreferrer")[^>]*>Administration</a>')
        self.assertIn('Administration', identity_block)
        self.assertIn('.public-footer-link {\n      font-size: 0.82rem;', content)
        self.assertLess(
            content.index('Platform version v13.0'),
            content.index('href="/admin" target="_blank" rel="noopener noreferrer">Administration</a>'),
        )

    def test_administration_link_has_required_target_attributes(self):
        content = self.public_index_html()
        self.assertRegex(content, r'<a\b(?=[^>]*class="public-footer-link")(?=[^>]*href="/admin")(?=[^>]*target="_blank")(?=[^>]*rel="noopener noreferrer")[^>]*>Administration</a>')
        self.assertIn('target="_blank"', content)
        self.assertIn('rel="noopener noreferrer"', content)

    def test_existing_public_footer_navigation_remains_present(self):
        content = self.public_index_html()
        for href, label in (
            ('/records', 'Records'),
            ('/conditions', 'Conditions'),
            ('/patterns', 'Patterns'),
            ('/stats', 'Stats'),
            ('/graph', 'Graph'),
            ('/api/docs', 'API docs'),
            ('/documents', 'Public Document Library'),
        ):
            with self.subTest(label=label):
                self.assertIn(f'href="{href}"', content)
                self.assertIn(f'>{label}</a>', content)

    def test_public_library_link_appears_after_api_docs(self):
        content = self.public_index_html()
        footer_nav = content.split('<nav aria-label="Archive links" class="public-footer-nav"', 1)[1].split('</nav>', 1)[0]
        for href, label in (("/api/docs", "API docs"), ("/documents", "Public Document Library")):
            with self.subTest(href=href):
                self.assertRegex(footer_nav, rf'<a\b(?=[^>]*href="{href}")(?=[^>]*target="_blank")(?=[^>]*rel="noopener noreferrer")[^>]*>{label}</a>')
        self.assertLess(
            footer_nav.index('href="/api/docs"'),
            footer_nav.index('href="/documents"'),
        )

    def test_public_footer_does_not_add_admin_navigation_to_public_links(self):
        footer_nav = self.public_index_html().split('<nav aria-label="Archive links" class="public-footer-nav"', 1)[1].split('>', 1)[1].split('</nav>', 1)[0]
        self.assertIn('href="/documents"', footer_nav)
        self.assertIn('>Public Document Library</a>', footer_nav)
        self.assertNotIn('>Public Library</a>', footer_nav)
        self.assertNotIn('>Documents</a>', footer_nav)
        self.assertNotIn('href="/admin"', footer_nav)
        self.assertNotIn('Administration', footer_nav)

    def test_footer_does_not_expose_private_administrative_state(self):
        footer = self.public_index_html().split('<footer class="public-footer">', 1)[1]
        for private_text in (
            'Pending Intake',
            'Under Review',
            'Approved',
            'Archived',
            'Rejected',
            'Review Queue',
            'private intake',
            'lifecycle count',
        ):
            with self.subTest(private_text=private_text):
                self.assertNotIn(private_text, footer)

    def test_unauthenticated_admin_link_route_renders_login_ui(self):
        response = admin_session.admin_dashboard_page(FakeRequest())
        self.assertIn("Civic Decision Engine Admin", response.content)
        self.assertIn('type="password"', response.content)
        self.assertIn('/admin/login', response.content)
        self.assertNotIn('{"detail":"admin_session_unauthorized"}', response.content)

    def test_authenticated_admin_behavior_remains_unchanged(self):
        with patch.dict(
            os.environ,
            {
                'ADMIN_USERNAME': 'admin-user',
                'ADMIN_PASSWORD': 'admin-password',
                'CDE_ADMIN_SESSION_SECRET': 'session-secret',
            },
            clear=False,
        ):
            session = admin_session.create_admin_session("admin-user")
            response = admin_session.admin_dashboard_page(
                FakeRequest(cookies={admin_session.SESSION_COOKIE_NAME: session})
            )
        self.assertIn('CDE Administration Console', response.content)
        self.assertIn('href="/admin/document-intake#new-intake"', response.content)


if __name__ == "__main__":
    unittest.main()
