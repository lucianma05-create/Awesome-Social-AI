#!/usr/bin/env python3
"""Validate scene-based catalogue records and their classification evidence."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

from catalog_schema import (SCHEMA_VERSION, MULTI_FIELDS, SINGLE_FIELDS,
                            EVIDENCE_FIELDS, REVIEW_STATUSES)

ID_PATTERN = r"[a-z0-9]+(?:-[a-z0-9]+)*"


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_catalog(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION or not isinstance(data.get("papers"), dict):
        raise ValueError(f"expected schema_version '{SCHEMA_VERSION}' and a papers object")
    return data


def valid_url(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value)
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
    except ValueError:
        return False


def validate_record(record_id: str, record: object, paper_dir: Path) -> list[str]:
    messages = []
    def error(message):
        messages.append(f"{record_id}: {message}")
    if not isinstance(record, dict):
        return [f"{record_id}: record must be an object"]
    if not re.fullmatch(ID_PATTERN, record_id):
        error("invalid paper ID; use lowercase letters, digits, and hyphens")
    for field in ("title", "venue", "annotated_by"):
        if not isinstance(record.get(field), str) or not record[field].strip():
            error(f"{field} must be a non-empty string")
    year = record.get("year")
    if type(year) is not int or not 1800 <= year <= 2100:
        error("year must be an integer between 1800 and 2100")
    if not valid_url(record.get("paper_url")):
        error("paper_url must be an http(s) paper URL")
    for field in ("code_url", "preprint_url"):
        if record.get(field) is not None and not valid_url(record[field]):
            error(f"{field} must be an http(s) URL or null")
    doi = record.get("doi")
    if doi is not None and (not isinstance(doi, str) or not re.fullmatch(r"10\.\d{4,9}/\S+", doi)):
        error("doi must be a bare DOI identifier or null")
    summary = record.get("summary_path")
    if summary is not None:
        if (not isinstance(summary, str) or not summary.startswith("paper/")
                or ".." in PurePosixPath(summary).parts or not summary.endswith(".md")):
            error("summary_path must be null or a Markdown path inside paper/")
        elif not (paper_dir.parent / summary).is_file():
            error("summary_path does not refer to an existing file")
    status = record.get("review_status")
    if not isinstance(status, str) or status not in REVIEW_STATUSES:
        error(f"review_status must be one of {sorted(REVIEW_STATUSES)}")
    for field, allowed in MULTI_FIELDS.items():
        values = record.get(field, [])
        if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
            error(f"{field} must be a list of strings")
        elif len(values) != len(set(values)) or set(values) - allowed:
            error(f"{field} must contain unique values from {sorted(allowed)}")
    for field, allowed in SINGLE_FIELDS.items():
        value = record.get(field)
        if value is None and status in {"draft", "needs_review", "unclassified"}:
            continue
        if not isinstance(value, str) or value not in allowed:
            error(f"{field} must be one of {sorted(allowed)}")
    if status == "reviewed":
        reviewer = record.get("reviewed_by")
        if not isinstance(reviewer, str) or not reviewer.strip() or reviewer == record.get("annotated_by"):
            error("reviewed_by must name a reviewer different from annotated_by")
    evidence = record.get("classification_evidence", [])
    if not isinstance(evidence, list):
        error("classification_evidence must be a list")
        return messages
    supported = set()
    for item in evidence:
        if not isinstance(item, dict):
            error("each classification_evidence item must be an object")
            continue
        field, value = item.get("field"), item.get("value")
        if not isinstance(field, str) or field not in EVIDENCE_FIELDS or not isinstance(value, str):
            error("evidence must specify a known field and string value")
            continue
        actual = record.get(field, [])
        if not (value in actual if isinstance(actual, list) else value == actual):
            error(f"evidence refers to unselected {field}: {value}")
        if not isinstance(item.get("source"), str) or not item["source"].strip():
            error(f"evidence for {field}: {value} needs a source")
        if not any(isinstance(item.get(k), str) and item[k].strip() for k in ("quote", "rationale")):
            error(f"evidence for {field}: {value} needs a quote or rationale")
        quote = item.get("quote")
        if quote and isinstance(item.get("source"), str) and item["source"] in {"abstract", "tag_text"}:
            source_text = record.get(item["source"]) or ""
            if not isinstance(quote, str) or quote not in source_text:
                error(f"evidence quote for {field}: {value} is absent from {item['source']}")
        supported.add((field, value))
    if status in {"auto_extracted", "reviewed"}:
        if not record.get("scenes"):
            error("published records require at least one scene")
        required = {(field, value) for field in MULTI_FIELDS for value in (record.get(field) if isinstance(record.get(field), list) else []) if isinstance(value, str)}
        required |= {(field, record.get(field)) for field in SINGLE_FIELDS if isinstance(record.get(field), str)
                     and not (field == "horizon" and record[field] == "Unspecified")}
        for field, value in sorted(required - supported):
            error(f"missing evidence for {field}: {value}")
    return messages


def identity_keys(record):
    keys = []
    for field in ("paper_url", "preprint_url"):
        url = record.get(field)
        if not isinstance(url, str):
            continue
        arxiv = re.search(r"arxiv.org/(?:abs|pdf|html)/(\d+\.\d+)", url)
        keys.append("arxiv:" + arxiv[1] if arxiv else url.lower().removesuffix('/').removesuffix('.pdf'))
    if isinstance(record.get("doi"), str):
        keys.append("doi:" + record["doi"].lower())
    if isinstance(record.get("title"), str):
        keys.append("title:" + re.sub(r"[^\w]", "", record["title"].casefold()))
    return set(keys)


def validate_catalog(data: dict, paper_dir: Path, strict: bool = False) -> list[str]:
    records = data["papers"]
    errors = []
    seen = {}
    summaries = set()
    for record_id, record in records.items():
        errors.extend(validate_record(record_id, record, paper_dir))
        if not isinstance(record, dict):
            continue
        for identity in identity_keys(record):
            if identity in seen:
                errors.append(f"duplicate paper: {record_id} and {seen[identity]} share {identity}")
            seen[identity] = record_id
        if isinstance(record.get("summary_path"), str):
            summaries.add(record["summary_path"])
    if strict:
        missing = {"paper/" + path.name for path in paper_dir.glob("*.md")} - summaries
        if missing:
            errors.append(f"coverage: {len(missing)} summary files lack metadata records")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", default="metadata/papers.json")
    parser.add_argument("--paper-dir", default="paper")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    try:
        data = load_catalog(Path(args.metadata))
        errors = validate_catalog(data, Path(args.paper_dir), args.strict)
    except (OSError, ValueError) as exc:
        print(f"Metadata error: {exc}", file=sys.stderr)
        return 2
    print(f"Catalogue records: {len(data['papers'])}")
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    print("Metadata validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
