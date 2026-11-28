"""Regression checks for publication and contributor entry points."""

import copy
import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import render_readme_catalog as render
import update_readme
import validate_metadata
import add_paper
import llm_tag_abstracts as extractor
from catalog_schema import SCHEMA_VERSION, MULTI_FIELDS, SINGLE_FIELDS


def record(status="reviewed"):
    example = json.loads((ROOT / "metadata/paper.example.json").read_text())
    item = copy.deepcopy(next(iter(example.values())))
    item.update(review_status=status, annotated_by="contributor", reviewed_by="maintainer",
                scenes=["General & Cross-scenario"], type="Method")
    item["classification_evidence"] = [
        {"field": "scenes", "value": "General & Cross-scenario", "source": "test fixture", "rationale": "General scope"},
        {"field": "type", "value": "Method", "source": "test fixture", "rationale": "Proposed method"},
    ]
    return item


def readme():
    sections = []
    for anchor, _ in render.SECTION_ORDER:
        sections.append(f'<a id="{anchor}"></a>\n<details>\n<summary>Section · 0 papers</summary>\n\n'
                        '<!-- CATALOGUE:START -->\n<!-- CATALOGUE:END -->\n\n</details>\n')
    return 'Papers-0- Summaries-0-\n' + ''.join(sections)


class CatalogueTests(unittest.TestCase):
    def test_template_passes_validation_as_draft(self):
        example = json.loads((ROOT / "metadata/paper.example.json").read_text())
        for key, item in example.items():
            self.assertRegex(key, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
            self.assertEqual(item["review_status"], "draft")
            self.assertEqual(validate_metadata.validate_record(key, item, ROOT / "paper"), [])

    def test_publication_states_and_counts(self):
        records = []
        for status in ["draft", "needs_review", "reviewed", "auto_extracted", "unclassified"]:
            item = record(status)
            item["title"] = status
            records.append(item)
        output = render.render_catalog(readme(), records)
        self.assertIn('Papers-3-', output)
        self.assertIn('General & Cross-scenario</b> · 3 papers', output)
        for status in ["draft", "needs_review"]:
            self.assertNotIn(f'[{status}]', output)
            self.assertEqual(render.entry(record(status)), "")
        for status in ["reviewed", "auto_extracted", "unclassified"]:
            self.assertIn(f'[{status}]', output)

    def test_hidden_notes_excluded_from_badge(self):
        with tempfile.TemporaryDirectory() as directory:
            note = Path(directory) / "note.md"
            note.write_text("Note")
            hidden, published = record("draft"), record()
            hidden["summary_path"] = str(note)
            output = render.render_catalog(readme(), [hidden, published])
            self.assertIn('Summaries-0-', output)
            published["summary_path"] = str(note)
            output = render.render_catalog(readme(), [hidden, published])
            self.assertIn('Summaries-1-', output)

    def test_review_status_is_internal_and_not_rendered(self):
        item = record("auto_extracted")
        for chinese in (False, True):
            self.assertNotIn('Status:', render.entry(item, include_summary=False, chinese=chinese))
        self.assertEqual(item['review_status'], 'auto_extracted')


    def test_unclassified_has_no_keywords(self):
        item = record("unclassified")
        item['keywords'] = ['Affect']
        self.assertNotIn('Keywords:', render.entry(item))

    def test_published_paper_keeps_preprint_access_in_both_languages(self):
        item = record()
        item.update(paper_url='https://aclanthology.org/2021.acl-long.56/',
                    preprint_url='https://arxiv.org/abs/2010.09954')
        for chinese in (False, True):
            output = render.entry(item, include_summary=chinese, chinese=chinese)
            self.assertIn(item['paper_url'], output)
            self.assertIn(item['preprint_url'], output)

    def test_optional_publication_identifiers_are_validated(self):
        item = record()
        item.update(doi='10.18653/v1/2021.acl-long.56', preprint_url='https://arxiv.org/abs/2010.09954')
        self.assertEqual(validate_metadata.validate_record('example-2026', item, ROOT / 'paper'), [])
        item.update(doi=42, preprint_url=[])
        errors = validate_metadata.validate_record('example-2026', item, ROOT / 'paper')
        self.assertTrue(any('doi' in error for error in errors))
        self.assertTrue(any('preprint_url' in error for error in errors))

    def test_render_is_stable_and_cleans_accumulated_blank_lines(self):
        original = readme().replace('<!-- CATALOGUE:END -->\n\n', '<!-- CATALOGUE:END -->' + '\n' * 20)
        once = render.render_catalog(original, [record()])
        self.assertNotIn('\n' * 4, once)
        self.assertEqual(once, render.render_catalog(once, [record()]))

    def test_check_fails_for_stale_output_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'README.md'
            path.write_text(readme())
            metadata = Path(directory) / 'papers.json'
            metadata.write_text(json.dumps({'schema_version': SCHEMA_VERSION, 'papers': {'example': record()}}))
            command = [sys.executable, str(ROOT / 'scripts/render_readme_catalog.py'),
                       '--readme', str(path), '--metadata', str(metadata), '--check']
            before = path.read_bytes()
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(before, path.read_bytes())
            path.write_text(render.render_catalog(readme(), [record()], include_summary=False))
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_legacy_updater_refuses_current_format_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'README.md'
            path.write_text(readme())
            before = path.read_bytes()
            with self.assertRaisesRegex(SystemExit, 'check_catalog.py --fix'):
                update_readme.update_readme(str(path), directory)
            self.assertEqual(before, path.read_bytes())


    def test_multiple_scenes_keep_unique_badge_count(self):
        item = record()
        item['scenes'] = ['Persuasion & Negotiation', 'Cooperation & Coordination']
        output = render.render_catalog(readme(), [item])
        self.assertIn('Papers-1-', output)
        self.assertEqual(output.count(item['paper_url']), 2)

    def test_evaluated_tracking_does_not_imply_implemented_tracking(self):
        item = record()
        item.update(evaluated_capabilities=['State Tracking'], implemented_capabilities=[])
        output = render.entry(item)
        self.assertIn('Evaluated: `State Tracking`', output)
        self.assertNotIn('Implemented:', output)
        index = render.render_index([item])
        implemented = index.split('<a id="implemented-state-tracking"></a>')[1].split('</details>')[0]
        evaluated = index.split('<a id="evaluated-state-tracking"></a>')[1].split('</details>')[0]
        self.assertNotIn(item['paper_url'], implemented)
        self.assertIn(item['paper_url'], evaluated)

    def test_minimal_draft_is_valid_but_cannot_be_published_without_classification(self):
        item = record('draft')
        item.update(scenes=[], type=None, classification_evidence=[])
        self.assertEqual(validate_metadata.validate_record('paper-2026', item, ROOT / 'paper'), [])
        item['review_status'] = 'reviewed'
        self.assertTrue(validate_metadata.validate_record('paper-2026', item, ROOT / 'paper'))

    def test_source_quote_is_checked(self):
        item = record()
        item.update(abstract='We track user beliefs.', implemented_capabilities=['State Tracking'])
        item['classification_evidence'].append({'field':'implemented_capabilities', 'value':'State Tracking',
                                                'source':'abstract', 'quote':'invented sentence'})
        self.assertTrue(any('absent' in error for error in validate_metadata.validate_record('paper-2026', item, ROOT / 'paper')))

    def test_import_rejects_duplicates_and_keeps_input_unchanged(self):
        item = record('draft')
        catalog = {'schema_version':SCHEMA_VERSION, 'papers':{'existing-2026':item}}
        proposed = record('draft')
        proposed.update(title='Different title', paper_url='https://example.net/paper',
                        preprint_url='https://arxiv.org/abs/2010.09954')
        catalog['papers']['existing-2026']['preprint_url'] = 'https://arxiv.org/pdf/2010.09954v2.pdf'
        before = copy.deepcopy(catalog)
        with self.assertRaisesRegex(ValueError, 'duplicate paper'):
            add_paper.import_records(catalog, {'new-2026':proposed}, ROOT / 'paper')
        self.assertEqual(catalog, before)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            add_paper.import_records(catalog, {'existing-2026':proposed}, ROOT / 'paper')

    def test_import_cli_preview_and_write(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            metadata = path / 'papers.json'
            metadata.write_text(json.dumps({'schema_version':SCHEMA_VERSION,'papers':{}}))
            submission = path / 'submission.json'
            item = record('draft')
            item.update(paper_url='https://example.net/paper')
            submission.write_text(json.dumps({'paper-2026':item}))
            command = [sys.executable, str(ROOT / 'scripts/add_paper.py'), str(submission), '--metadata', str(metadata)]
            before = metadata.read_bytes()
            result = subprocess.run(command+['--dry-run'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            self.assertEqual(metadata.read_bytes(), before)
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            self.assertIn('paper-2026', json.loads(metadata.read_text())['papers'])

    def test_duplicate_json_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            json.loads('{"papers": {}, "papers": {}}', object_pairs_hook=validate_metadata.unique_object)

    def test_extractor_contract_preserves_role_separation_and_bibliography(self):
        item = record('draft')
        source = 'We evaluate state tracking with a benchmark.'
        result = {field:[] for field in extractor.MULTI}
        quote = {'evidence':source, 'start':0, 'end':len(source)}
        result.update(type={'value':'Benchmark', **quote}, horizon={'value':'Unspecified', 'evidence':''})
        result['scenes'] = [{'value':'General & Cross-scenario', **quote}]
        result['evaluated_capabilities'] = [{'value':'State Tracking', **quote}]
        extractor.validate(result, source)
        before = {key:item[key] for key in ['title','year','venue','paper_url']}
        extractor.apply(item, result, source, 'abstract', 'https://example.net/paper', 'test-model')
        self.assertEqual({key:item[key] for key in before}, before)
        self.assertEqual(item['implemented_capabilities'], [])
        self.assertEqual(item['evaluated_capabilities'], ['State Tracking'])
        result['evaluated_capabilities'][0]['evidence'] = 'fabricated'
        with self.assertRaisesRegex(ValueError, 'unverifiable'):
            extractor.validate(result, source)


    def test_invalid_field_shapes_report_errors_without_crashing(self):
        item = record()
        item.update(implemented_capabilities=None, scenes=[{}], paper_url='http://[')
        errors = validate_metadata.validate_record('paper-2026', item, ROOT / 'paper')
        self.assertTrue(any('implemented_capabilities' in error for error in errors))
        self.assertTrue(any('scenes' in error for error in errors))
        self.assertTrue(any('paper_url' in error for error in errors))

    def test_documented_vocabulary_matches_shared_schema(self):
        text = (ROOT / 'metadata/KEYWORDS.md').read_text()
        block = text.split('<!-- VOCABULARY:START -->')[1].split('<!-- VOCABULARY:END -->')[0]
        for field, values in {**SINGLE_FIELDS, **MULTI_FIELDS}.items():
            line = next(line for line in block.splitlines() if line.startswith('| `'+field+'` |'))
            documented = set(re.findall(r'`([^`]+)`', line)) - {field}
            self.assertEqual(documented, set(values), field)

    def test_legacy_classifiers_cannot_modify_v2(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'papers.json'
            path.write_text(json.dumps({'schema_version':SCHEMA_VERSION,'papers':{}}))
            before = path.read_bytes()
            for script in ['auto_tag_titles.py','auto_tag_abstracts.py','import_legacy_catalog.py']:
                result = subprocess.run([sys.executable, str(ROOT / 'scripts' / script), '--metadata', str(path)],
                                        capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0, script)
                self.assertIn('Legacy schema-v1 tool', result.stderr)
                self.assertEqual(path.read_bytes(), before)

    def test_renderer_refuses_invalid_catalogue_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            readme_path = path / 'README.md'
            readme_path.write_text(readme())
            item = record()
            item.update(scenes=[], classification_evidence=[])
            metadata = path / 'papers.json'
            metadata.write_text(json.dumps({'schema_version':SCHEMA_VERSION,'papers':{'paper-2026':item}}))
            before = readme_path.read_bytes()
            result = subprocess.run([sys.executable, str(ROOT / 'scripts/render_readme_catalog.py'),
                                     '--metadata', str(metadata), '--readme', str(readme_path)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(readme_path.read_bytes(), before)


    def test_readme_language_and_requested_section_order(self):
        english = (ROOT / 'README.md').read_text()
        chinese = (ROOT / 'README_CN.md').read_text()
        self.assertIsNone(re.search(r'[\u3400-\u9fff]', english))
        self.assertEqual(re.findall(r'^## (.+)$', english, re.MULTILINE),
                         ['1 Scope', '2 Multi-dimensional Index', '3 Repository Structure', '4 Contributing'])
        self.assertEqual(re.findall(r'^## (.+)$', chinese, re.MULTILINE),
                         ['1 收录范围', '2 多维索引', '3 仓库结构', '4 贡献'])

    def test_readme_has_one_scene_navigation_and_no_standalone_empty_anchors(self):
        for filename in ['README.md','README_CN.md']:
            text = (ROOT / filename).read_text()
            self.assertIsNone(re.search(r'^<(?:a|span) id="[^"]+"></(?:a|span)>$', text, re.MULTILINE))
            for anchor, scene in render.SECTION_ORDER:
                self.assertEqual(text.count(f'id="{anchor}"'), 1)
                self.assertNotRegex(text, r'(?m)^- \[.*\]\(#' + anchor + r'\)$')
            self.assertLess(text.index('INDEX.md#implemented-state-tracking'), text.index('<!-- SCENES:START -->'))
            tail = text.split('<!-- SCENES:END -->')[1]
            self.assertTrue(tail.lstrip().startswith('## '))

    def test_readme_index_links_have_valid_targets(self):
        index = (ROOT / 'INDEX.md').read_text()
        anchors = set(re.findall(r'<a id="([^"]+)">', index))
        for filename in ['README.md','README_CN.md']:
            for anchor in re.findall(r'\(INDEX\.md#([^)]+)\)', (ROOT / filename).read_text()):
                self.assertIn(anchor, anchors)


if __name__ == '__main__':
    unittest.main()
