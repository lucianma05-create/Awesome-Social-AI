#!/usr/bin/env python3
"""Extract source-backed scene/type/keyword labels for the schema-v2 catalogue.

The default invocation previews candidates without external calls. --write opts
into API calls and serialized catalogue updates; the caller must first agree on
model, count, cost and write scope. Exact source quotes are checked before
acceptance. Only horizon Unspecified permits empty evidence. Human-reviewed
records and previously rejected records are skipped by default.
"""

from __future__ import annotations

import argparse
import datetime as dt
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


V2_MARKER = "llm-scene-extractor-v3"

from catalog_schema import MULTI_FIELDS, SINGLE_FIELDS
from validate_metadata import load_catalog

VALUES = {**SINGLE_FIELDS, **MULTI_FIELDS}
MULTI = tuple(MULTI_FIELDS)

FACET_RULES = """FACET RULES:
- scenes describe application settings; select every supported setting, not the mechanism. Use General & Cross-scenario when the source establishes general-purpose or cross-domain scope, not as an unsupported default.
- type describes the PRIMARY contribution. Reporting experiments does not turn a Method into Evaluation. Empirical Study is an original human/interaction study; User Simulator is a simulator as the main contribution.
- implemented_capabilities describe mechanisms actually implemented by the proposed system. evaluated_capabilities describe abilities measured by a task or study. A benchmark may evaluate tracking without implementing online tracking.
- State Tracking requires updating or maintaining the same partner's states across observations. Static questions and full-history retrospective reconstruction are State Understanding unless online updating is explicitly tested.
- State Prediction requires a future mental/goal/preference/trust state target. Predicting utterances or actions alone is Response Simulation or Behavior Prediction (evaluation targets), not future latent-state prediction.
- State-conditioned Decision requires a partner-state estimate that affects action/strategy selection; merely outputting a state label is insufficient.
- Adaptation requires feedback-driven revision of persistent profiles, prediction models, retrieval rules or policies; transient state filtering alone does not establish it. Generic parameter training alone is insufficient.
- User/Partner Modeling concerns an identifiable user, partner or group model; not every social interaction paper requires it. Social Context requires using social structure/norms/roles in reasoning, not merely studying a cultural setting.
- horizon describes interaction duration, not observed history length, forecast horizon or internal rollout length. Use Unspecified without explicit evidence.
- methods are optional key technical routes. Never infer a label from the title or the legacy primary section. Every selected label needs a verbatim source quote."""


TRANS = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-"})


def normal(text: str) -> str:
    text = text.casefold().translate(TRANS)
    return re.sub(r"\s+", " ", text).strip()


def locate(source_text: str, quote: str) -> list[int] | None:
    """Locate quote in source (case-insensitive, Unicode-normalized).

    Transliteration is 1:1 in length, so indices in the translated text equal
    indices in the original. Returns None when the quote spans a
    whitespace-normalization boundary.
    """
    if not source_text or not quote:
        return None
    match = re.search(re.escape(quote.translate(TRANS)), source_text.translate(TRANS), re.IGNORECASE)
    if match:
        return [match.start(), match.end()]
    return None


CITATION_LIKE = re.compile(r"Proceedings of|Technical Papers|\(pp\.|Vol\. \d|—\s*\d{4}|"
                           r"Findings of the Association|Annual Meeting of the Association|"
                           r"Long Papers|Short Papers|\d{4}\.\s*\d{4}\.?$", re.IGNORECASE)


def is_citation_only(text: str) -> bool:
    if re.search(r"[一-鿿]", text):
        return False  # CJK prose has no spaces; the word-count heuristic does not apply
    return len(text) < 500 and (bool(CITATION_LIKE.search(text)) or len(text.split()) < 20)


def source_for(record: dict) -> tuple[str, str, str | None]:
    abstract = record.get("abstract") or ""
    tag_text = record.get("tag_text") or ""
    # Citation lines are bibliographic, not prose: prefer real notes over them.
    if abstract and not is_citation_only(abstract):
        return abstract, "abstract", record.get("abstract_source")
    if tag_text:
        return tag_text, record.get("tag_text_source", "recorded_text"), record.get("tag_text_url")
    return abstract, "abstract", record.get("abstract_source")


def prompt(record: dict, text: str, source_type: str, source_url: str | None) -> str:
    taxonomy = "\n".join(f"- {key}: {', '.join(sorted(values))}" for key, values in VALUES.items())
    contract = {field: {"value": "...", "evidence": "exact quote", "start": 0, "end": 10}
                for field in SINGLE_FIELDS}
    contract.update({field: [{"value": "...", "evidence": "exact quote", "start": 0, "end": 10}]
                     for field in MULTI})
    return f"""Classify a Social AI catalogue record using ONLY the supplied source.
{FACET_RULES}
VOCABULARY:
{taxonomy}
SOURCE TYPE: {source_type}
SOURCE URL: {source_url or 'not recorded'}
SOURCE:
{text}
Return JSON only matching this shape: {json.dumps(contract)}
Every selected label needs a SHORT exact contiguous source substring (3-12 words), with character offsets.
Omit unsupported multi-label values (use []). horizon Unspecified alone permits empty evidence and null offsets.
"""


def extract_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I)
    return json.loads(text)


def check_evidence(item: dict, source_text: str, label: str) -> None:
    evidence = item.get("evidence")
    if not isinstance(evidence, str) or not evidence.strip() or evidence not in source_text:
        raise ValueError(f"unverifiable {label} evidence: expected an exact source substring")


def validate(result: dict, source_text: str) -> None:
    if not isinstance(result, dict):
        raise ValueError("expected a JSON object")
    for field in SINGLE_FIELDS:
        item = result.get(field)
        if not isinstance(item, dict) or not isinstance(item.get("value"), str) or item["value"] not in VALUES[field]:
            raise ValueError(f"invalid {field}")
        if field == "horizon" and item["value"] == "Unspecified":
            continue
        check_evidence(item, source_text, field)
    if not result.get("scenes"):
        raise ValueError("at least one source-supported scene is required")
    for field in MULTI:
        items = result.get(field)
        if not isinstance(items, list):
            raise ValueError(f"invalid {field}")
        seen = set()
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get("value"), str) or item["value"] not in VALUES[field] or item["value"] in seen:
                raise ValueError(f"invalid {field} label")
            check_evidence(item, source_text, field)
            seen.add(item["value"])


def call(base_url: str, token: str, model: str, user_prompt: str, max_tokens: int, reasoning_effort: str,
         followup: tuple[str, str] | None = None) -> str:
    """Return the assistant's raw text block (not parsed)."""
    url = base_url.rstrip("/") + "/v1/messages"
    messages = [{"role": "user", "content": user_prompt}]
    if followup is not None:
        messages += [{"role": "assistant", "content": followup[0]},
                     {"role": "user", "content": followup[1]}]
    request_body = {
        "model": model, "max_tokens": max_tokens, "temperature": 0,
        "reasoning": {"effort": reasoning_effort},
        "system": "Return only valid JSON. Never invent evidence.",
        "messages": messages,
    }
    if reasoning_effort == "none":
        request_body["thinking"] = {"type": "disabled"}
    body = json.dumps(request_body).encode()
    request = urllib.request.Request(url, data=body, headers={
        "content-type": "application/json", "x-api-key": token,
        "anthropic-version": "2023-06-01",
    })
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = json.load(response)
    content = payload.get("content", [])
    text_block = next((item for item in content if item.get("type") == "text"), None) if isinstance(content, list) else None
    if not text_block:
        block_types = [item.get("type", "unknown") for item in content] if isinstance(content, list) else []
        raise ValueError(f"response contains no Anthropic text block; keys={sorted(payload)} content_types={block_types}")
    return text_block["text"]


def offset_of(item: dict, source_text: str) -> list[int] | None:
    # Never trust model offsets blindly: locate the quote ourselves so the
    # recorded offset always slices the source to the evidence.
    return locate(source_text, item.get("evidence", ""))


def apply(record: dict, result: dict, source_text: str, source_type: str, source_url: str | None, model: str) -> None:
    evidence = []
    # Store the selected source under a stable field so exact quotes remain checkable.
    source_field = "abstract" if source_type == "abstract" else "tag_text"
    record[source_field] = source_text
    for field in VALUES:
        items = result[field] if field in MULTI else [result[field]]
        record[field] = [item["value"] for item in items] if field in MULTI else items[0]["value"]
        for item in items:
            if field == "horizon" and item["value"] == "Unspecified":
                continue
            evidence.append({"field": field, "value": item["value"], "quote": item["evidence"],
                             "source": source_field, "source_url": source_url,
                             "quote_offset": offset_of(item, source_text)})
    record.update(review_status="auto_extracted", annotated_by=V2_MARKER,
                  classification_evidence=evidence,
                  llm_tagging={"model": model, "source_type": source_type, "source_url": source_url,
                               "tagged_at": dt.date.today().isoformat()})
    record.pop("reviewed_by", None)


def classify(task: tuple[str, dict], base_url: str, token: str, model: str, max_tokens: int,
             reasoning_effort: str) -> tuple[str, dict, str, str, str | None, dict | None, Exception | None]:
    paper_id, record = task
    try:
        text, source_type, source_url = source_for(record)
        if is_citation_only(text) or len(normal(text)) < 60:
            raise ValueError("insufficient source text for evidence extraction")
        user_prompt = prompt(record, text, source_type, source_url)
        raw = call(base_url, token, model, user_prompt, max_tokens, reasoning_effort)
        try:
            result = extract_json(raw)
            validate(result, text)
        except (ValueError, json.JSONDecodeError) as error:
            correction = (
                f"Your previous response was rejected: {error}. Return ONLY the corrected JSON. "
                "Evidence MUST come from the SOURCE text shown above; never use title words or outside knowledge. "
                "Copy every evidence as a SHORT (3-12 word) contiguous span of SOURCE, character-for-character. "
                "Never merge, splice, paraphrase, or use ellipsis. Label values must match VOCABULARY exactly. "
                "Horizon Unspecified uses evidence \"\". Use [] when no label fits."
            )
            raw = call(base_url, token, model, user_prompt, max_tokens, reasoning_effort, followup=(raw, correction))
            result = extract_json(raw)
            validate(result, text)
        return paper_id, record, text, source_type, source_url, result, None
    except (ValueError, KeyError, json.JSONDecodeError, OSError, http.client.HTTPException) as error:
        return paper_id, record, "", "", None, None, error


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", default="metadata/papers.json")
    parser.add_argument("--base-url", default=os.getenv("ANTHROPIC_BASE_URL", ""))
    parser.add_argument("--model", default=os.getenv("ANTHROPIC_MODEL", ""))
    parser.add_argument("--limit", type=int, default=214)
    parser.add_argument("--write", action="store_true", help="permit external API calls and metadata writes")
    parser.add_argument("--resume", action="store_true", help="skip records already annotated by this extractor version")
    parser.add_argument("--skip-annotated-by", default="", help="comma-separated annotated_by values to exclude")
    parser.add_argument("--only-with-capability", default="", help="only re-tag records whose implemented or evaluated capabilities contain this tag")
    parser.add_argument("--pause", type=float, default=0.2, help="seconds between requests (single worker only)")
    parser.add_argument("--workers", type=int, default=1, help="concurrent API requests (default: 1)")
    parser.add_argument("--max-tokens", type=int, default=3000)
    parser.add_argument("--reasoning-effort", choices=("none", "low", "high", "max"), default="none")
    parser.add_argument("--retry-rejected", action="store_true", help="explicitly retry previously rejected records")
    args = parser.parse_args()
    payload = load_catalog(Path(args.metadata))
    skip = {value for value in args.skip_annotated_by.split(",") if value}
    if args.resume:
        skip.add(V2_MARKER)
    candidates = [
        (paper_id, record) for paper_id, record in payload["papers"].items()
        if (record.get("abstract") or record.get("tag_text"))
        and record.get("annotated_by") not in skip
        and record.get("review_status") != "reviewed"
        and (args.retry_rejected or not record.get("llm_tagging_error"))
        and (not args.only_with_capability or args.only_with_capability in record.get("implemented_capabilities", []) + record.get("evaluated_capabilities", []))
    ][:args.limit]
    print(f"Candidates: {len(candidates)}; model: {args.model or 'NOT CONFIGURED'}; endpoint: {args.base_url or 'NOT CONFIGURED'}"
          + (f"; capability filter: {args.only_with_capability}" if args.only_with_capability else ""))
    if not args.write:
        print("Dry run only. Pass --write to make API calls and update metadata.")
        return
    token = os.getenv("ANTHROPIC_AUTH_TOKEN")
    if not token or not args.base_url or not args.model:
        raise SystemExit("ANTHROPIC_AUTH_TOKEN, ANTHROPIC_BASE_URL, and ANTHROPIC_MODEL must be configured.")
    if args.workers < 1:
        raise SystemExit("--workers must be positive")
    accepted = rejected = completed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = [executor.submit(classify, task, args.base_url, token, args.model, args.max_tokens,
                                   args.reasoning_effort) for task in candidates]
        for future in as_completed(futures):
            paper_id, record, source_text, source_type, source_url, result, error = future.result()
            completed += 1
            if error is None:
                apply(record, result, source_text, source_type, source_url, args.model)
                record.pop("llm_tagging_error", None)
                accepted += 1
                print(f"[{completed}/{len(candidates)}] accepted {paper_id}")
            else:
                rejected += 1
                record["llm_tagging_error"] = {
                    "model": args.model, "rejected_at": dt.date.today().isoformat(), "reason": str(error),
                }
                print(f"[{completed}/{len(candidates)}] rejected {paper_id}: {error}", file=sys.stderr)
            # Writes are deliberately serialized: workers never mutate the catalogue.
            Path(args.metadata).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            if args.workers == 1:
                time.sleep(args.pause)
    print(f"Accepted: {accepted}; rejected: {rejected}")


if __name__ == "__main__":
    main()
