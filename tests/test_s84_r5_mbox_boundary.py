"""Focused tests for the incomplete fail-closed MBOX boundary."""
import unittest
from unittest.mock import patch
from pathlib import Path

from api import document_intake


class OriginalFileBoundaryTests(unittest.TestCase):
    def test_published_mbox_is_denied_without_resolving_original(self):
        item = {"document_type": "mbox", "status": "published", "visibility": "private"}
        with patch.object(document_intake, "load_published_document", return_value=item), patch.object(document_intake, "intake_document_file") as resolve:
            with self.assertRaisesRegex(ValueError, "public_mbox_disclosure_not_authorized"):
                document_intake.published_document_file("synthetic")
            resolve.assert_not_called()

    def test_other_published_document_delegates_unchanged(self):
        item = {"document_type": "pdf", "status": "published"}
        expected = (Path("/synthetic/file.pdf"), item)
        with patch.object(document_intake, "load_published_document", return_value=item), patch.object(document_intake, "intake_document_file", return_value=expected) as resolve:
            self.assertEqual(document_intake.published_document_file("synthetic"), expected)
            resolve.assert_called_once_with("synthetic", metadata=item, root=None)
