#!/usr/bin/env python3
"""Import a small {paper-id: record} submission into the catalogue safely."""
from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import tempfile
from urllib.parse import urlparse

from validate_metadata import load_catalog, unique_object, validate_catalog

ROOT = Path(__file__).resolve().parents[1]


def import_records(catalog, proposed, paper_dir):
    if not isinstance(proposed, dict) or not proposed:
        raise ValueError('Submission must be a non-empty {paper-id: record} object; see metadata/paper.example.json.')
    updated = copy.deepcopy(catalog)
    for paper_id, record in proposed.items():
        if paper_id in updated['papers']:
            raise ValueError(f'Paper ID already exists: {paper_id}. Edit its existing record to add a note or correction.')
        if not isinstance(record, dict):
            raise ValueError(f'{paper_id}: record must be an object')
        if urlparse(record.get('paper_url') or '').hostname == 'example.org' or record.get('annotated_by') == 'replace-with-your-github-username':
            raise ValueError(f'{paper_id}: replace the template placeholders before importing.')
        updated['papers'][paper_id] = record
    errors = validate_catalog(updated, paper_dir)
    if errors:
        raise ValueError('\n'.join(errors))
    return updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('submission', type=Path, help='small JSON file copied from metadata/paper.example.json')
    parser.add_argument('--metadata', type=Path, default=ROOT / 'metadata/papers.json')
    parser.add_argument('--dry-run', action='store_true', help='validate and detect duplicates without writing')
    args = parser.parse_args()
    try:
        catalog = load_catalog(args.metadata)
        proposed = json.loads(args.submission.read_text(encoding='utf-8'), object_pairs_hook=unique_object)
        updated = import_records(catalog, proposed, ROOT / 'paper')
        if args.dry_run:
            print(f'Would import {len(proposed)} paper(s). No files changed.')
            return 0
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=args.metadata.parent,
                                             prefix='.papers-', suffix='.json', delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(json.dumps(updated, ensure_ascii=False, indent=2) + '\n')
            os.replace(temporary, args.metadata)
        finally:
            if temporary and temporary.exists():
                temporary.unlink()
    except (OSError, ValueError, TypeError) as exc:
        print(f'Import failed: {exc}')
        return 1
    print(f'Imported {len(proposed)} paper(s). Run python scripts/check_catalog.py --fix.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
