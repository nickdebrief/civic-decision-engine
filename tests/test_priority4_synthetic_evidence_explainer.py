import unittest
from pathlib import Path


CONTENT_PATH = Path("api/public_content/synthetic_evidence_explainer.html")
ORIENTATION_PATH = Path("api/public_content/understanding_the_record.html")
MAIN_PATH = Path("api/main.py")


class PriorityFourSyntheticEvidenceExplainerTests(unittest.TestCase):
    def setUp(self):
        self.content = CONTENT_PATH.read_text(encoding="utf-8")
        self.orientation = ORIENTATION_PATH.read_text(encoding="utf-8")
        self.main = MAIN_PATH.read_text(encoding="utf-8")

    def test_static_route_and_secondary_navigation_are_limited_to_the_approved_path(self):
        self.assertIn('@app.get("/understanding-the-record/synthetic-example", include_in_schema=False)', self.main)
        self.assertIn('Path("api/public_content/synthetic_evidence_explainer.html")', self.main)
        self.assertIn('href="/understanding-the-record/synthetic-example">See a fictional example of how to read recorded material</a>', self.orientation)
        self.assertIn('This short walkthrough is illustrative. It is not a published CDE record, document or case.', self.orientation)
        self.assertEqual(self.content.count('href="/understanding-the-record"'), 2)
        self.assertNotIn('href="/records"', self.content)
        self.assertNotIn('href="/documents"', self.content)
        self.assertNotIn('href="/archive"', self.content)

    def test_exact_founder_approved_boundary_copy_is_present(self):
        self.assertIn('See a fictional example of how to read recorded material', self.orientation)
        self.assertIn('This short walkthrough is illustrative. It is not a published CDE record, document or case.', self.orientation)
        for phrase in (
            'Fictional worked example — not an actual CDE record, document, case, person, institution or publication',
            'A fictional example: reading recorded material',
            'This page uses invented, non-sensitive material to show how different parts of a record can be read together. It does not describe a real event or organisation. It does not appear in CDE search, records, documents, archives or publication counts.',
            'What this example is for',
            'It does not decide what is true, resolve a dispute or establish legal liability.',
            'The fictional situation',
            'An Example participant asks a Fictional service team for the date of a fictional public information session. The material below is invented for explanation only. It is not correspondence, evidence or a record about any real person or institution.',
            'An illustrative record summary',
            'A Canonical Record is a structured way to bring together recorded material and context. It can help a reader see what was said, what source material is available, what happened later and what remains uncertain. It is not a verdict.',
            'Illustrative question:',
            'Was a date for the fictional information session provided?',
            'Illustrative status:',
            'The example contains a request and a response. It contains no material confirming whether a date was later provided.',
            'Illustrative material and relationships',
            'Illustrative participant statement',
            'The Example participant says that they asked for a session date.',
            'This is an attributed assertion: it records what the participant says. It is not, by itself, an established finding.',
            'Illustrative source note',
            'A fictional note records that a request was made.',
            'A source can help a reader understand where recorded information came from. Its presence does not prove every statement associated with it is true, and its absence would not prove that no request was made.',
            'Illustrative institutional response',
            'The Fictional service team says that it will check for a date.',
            'This is a recorded institutional response. It is not necessarily agreement with the participant’s account, an admission, a finding or proof that a later action occurred.',
            'Illustrative chronology and provenance',
            'Chronology helps a reader see sequence and provenance helps a reader ask where a statement came from. Neither one proves that one event caused another. A later event also does not automatically prove what happened earlier.',
            'Decisions, action and implementation',
            'This example contains no decision. If a record contains a decision, the reader should consider who made it, the authority under which they acted, what they decided, the reasons given and what they did not decide.',
            'A decision, recommendation, promise or report of action is not proof of implementation.',
            'Implementation needs its own supporting material. Where that material is missing or incomplete, the record should say so.',
            'What remains outstanding or unknown',
            'This fictional example does not include a later response, a decision, evidence of implementation or evidence that the fictional session occurred. Those are unknown or outstanding within this example.',
            'The absence of information from this example does not, by itself, establish that an event did not occur. It means only that the material is not included here. A reader should not fill the gap with an assumption.',
            'What publication means',
            'Publication makes material publicly available under the applicable publication arrangements. It does not, by itself, validate a statement, establish that a claim is true, endorse an institutional position, establish authorship, prove legal status or show that a matter is resolved.',
            'Public availability also does not automatically permit unrestricted use or processing of every part of the material.',
            'Closing reminder',
            'This was a fictional teaching example. It is not an actual CDE record, document, institution, person or publication. It cannot establish facts about anyone.',
            'Return to Understanding the Record to read the general guidance.',
        ):
            self.assertIn(phrase, self.content)

    def test_chronology_uses_the_approved_non_workflow_labels(self):
        for heading, sentence in (
            ('Earlier — request recorded', 'the participant statement and source note are included in this fictional example.'),
            ('Later — response recorded', 'the fictional service team’s response is included in this fictional example.'),
            ('Subsequent information — not included', 'the example contains no later material about whether a date was provided.'),
        ):
            self.assertIn(f'<h3>{heading}</h3><p>{sentence}</p>', self.content)
        self.assertNotIn('<ol', self.content)
        self.assertNotIn('Step 1', self.content)
        self.assertNotIn('Step 2', self.content)
        self.assertNotIn('Step 3', self.content)

    def test_semantic_responsive_and_keyboard_structure_is_present(self):
        self.assertIn('<main aria-labelledby="synthetic-example-heading">', self.content)
        self.assertEqual(self.content.count('<h1 '), 1)
        self.assertIn('<article lang="en">', self.content)
        self.assertIn('aria-label="Illustrative record summary"', self.content)
        self.assertIn('a:focus-visible{outline:3px solid #fff;outline-offset:3px}', self.content)
        self.assertIn('@media(max-width:600px)', self.content)
        self.assertIn('overflow-wrap:anywhere', self.content)
        self.assertNotIn('<script', self.content.lower())

    def test_static_example_has_no_operational_or_preview_mechanism(self):
        for forbidden in (
            'sha-256',
            'verification hash',
            'records.db',
            'sqlite',
            '<form',
            '<input',
            '<button',
            'download=',
            'preview',
            '.pdf',
            '.mbox',
            'mailto:',
            'api/',
        ):
            self.assertNotIn(forbidden, self.content.lower())
        self.assertIn('Example participant', self.content)
        self.assertIn('Fictional service team', self.content)


if __name__ == "__main__":
    unittest.main()
