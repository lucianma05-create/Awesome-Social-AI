# Contributing to Awesome Social AI

**[English](CONTRIBUTING.md)** | **[简体中文](CONTRIBUTING_CN.md)**

Recommend papers, add Chinese notes, or correct information. We cover **interactive social intelligence with an emphasis on dialogue**: partner understanding, affect and trust, norms, interaction decisions, user simulation, and adaptation. Chinese notes are optional.

## Option 1: recommend a paper (easiest)

Open the [recommendation form](https://github.com/lucianma05-create/Awesome-Social-AI/issues/new?template=recommend-paper.yml) with the **title, paper URL, and a short reason for inclusion**. A code URL is optional. No fork, Python, or classification is needed. Maintainers check duplicates, scope, and metadata. A recommendation does not imply acceptance.

## Option 2: submit a PR

Use **Python 3.10+**, with no third-party dependencies. Fork and clone the repository, create a branch, and run these steps from its root.

1. Search `metadata/papers.json` by title, DOI, and arXiv ID. To add a note or correction for an existing paper, edit its existing record.
2. Copy the small template:

   ```bash
   cp metadata/paper.example.json /tmp/my-paper.json
   ```

3. Edit `/tmp/my-paper.json`: replace the paper ID, title, year, venue, paper URL, and `annotated_by` (your GitHub username). IDs are unique lowercase letters/digits separated by hyphens, e.g. `short-paper-name-2026`. Use `null` for unavailable code or notes.
4. Keep `review_status: "draft"`. Classification and evidence arrays may remain empty and `type` may be `null`; do not guess. If you already have source-backed annotations, follow the [vocabulary](metadata/KEYWORDS.md).
5. Preview and import. The importer validates records and rejects duplicates before writing:

   ```bash
   python scripts/add_paper.py /tmp/my-paper.json --dry-run
   python scripts/add_paper.py /tmp/my-paper.json
   python scripts/check_catalog.py --fix
   python scripts/check_catalog.py
   ```

6. Commit metadata, optional notes, and generated changes; do not commit the temporary submission. Push to your fork and open a PR against `main`. **Drafts are hidden: adding only a draft normally leaves README and INDEX unchanged.**

Maintainers complete classification and evidence in the PR. A reviewer different from the annotator sets `reviewed_by` and `review_status: "reviewed"`, then rebuilds the catalogue. Disputed candidates use `needs_review` and remain unpublished. Merging a PR does not automatically publish its drafts.

## Classification

| Field | Rule |
| --- | --- |
| `scenes` | Multiple application settings: persuasion/negotiation, support/counseling, recommendation/sales, education, cooperation, open-ended interaction, task assistance, general/cross-scenario. Use exact English values from the vocabulary. |
| `type` | Primary contribution: System, Method, User Simulator, Dataset, Benchmark, Evaluation, Empirical Study, or Survey. Reporting experiments does not turn a method into an evaluation paper. |
| `keywords` | Objects and contexts, e.g. `User/Partner Modeling`, `Affect`, `Trust`, `Norms & Morality`. User modeling is not mandatory for every social intelligence paper. |
| `implemented_capabilities` | Mechanisms implemented by the system: `State Tracking`, `State Prediction`, `State-conditioned Decision`, `Adaptation`. Multiple labels are allowed. |
| `evaluated_capabilities` | Abilities or targets actually measured. A tracking benchmark need not implement an online tracking system. |
| `approaches`, `horizon` | Optional technical routes and interaction duration. Use `Unspecified` without explicit duration evidence. |

Every selected value in a published record, except `horizon: Unspecified`, needs `classification_evidence`. For example, only when this sentence occurs in the recorded abstract:

```json
{"field": "implemented_capabilities", "value": "State Tracking", "source": "abstract", "quote": "tracks user goal progression throughout conversations", "source_url": "https://aclanthology.org/2026.tacl-1.38/"}
```

Quotes must occur in the record's `abstract` or `tag_text`. For full-text evidence, use a section/page locator as `source` and provide `source_url`. Empty capability arrays indicate insufficient annotation, not established absence. `legacy_classification`, `primary_section`, and migration records are historical; do not fill or edit them for new submissions.

## Publications, notes, and checks

- Use the official publication page, year, and venue, distinguishing main conferences, Findings, and Industry. Optionally retain `preprint_url` and a bare `doi`. Keep IDs and existing note filenames stable when publication details change.
- Follow [Example.md](Example.md) for optional Chinese notes and set `summary_path`. Prefer `paper/<paper-id>.md` for new notes; existing names remain valid. Filename prefixes no longer determine classification. Put images in `image/` and use relative links.
- `python scripts/check_catalog.py` validates metadata, duplicates, note coverage, regression tests, and README/INDEX synchronization. `--fix` rebuilds both READMEs and INDEX after validation/tests pass. CI runs the same check.
- Do not edit generated catalogue entries or the index directly. `auto_extracted` entries are published; review status is retained only in metadata; `draft` and `needs_review` entries remain hidden.
- Contributors do not need an LLM API. The maintainer extractor `scripts/llm_tag_abstracts.py` previews by default; external batch runs require agreement on model, count, cost, and write scope. Legacy title/rule classifiers and table importers refuse the new schema.
