# Scene-based Social AI taxonomy / 场景与关键词体系

Schema **2.0.0**. The machine-readable vocabulary lives in [`scripts/catalog_schema.py`](../scripts/catalog_schema.py). / 机器词表统一维护在该文件中。

## Scope / 范围

Interactive social intelligence, with an emphasis on dialogue: understanding partners and social context, influencing/supporting/coordinating interaction, and learning from feedback. Include relevant multimodal, embodied/HRI, trust, normative and human-outcome studies. General memory/RL tools may remain as explicitly contextual supporting work in the general/cross-scenario collection; their inclusion does not establish a social or mental modeling mechanism. Pure mechanical control without social interaction is outside scope.

以对话为重点，覆盖交互式社会智能。信任、规范、关系、互动影响与具身协作都可以收录，不要求每篇论文都显式建模用户。通用方法作为支撑背景保留时，不因此获得心智建模或适应标签。

## Three views / 三项组织

- **Scene / 场景**: where the social interaction occurs. Multi-choice; the same paper can appear in several scenes. Counts in the overall badge remain unique-paper counts.
- **Type / 工作类型**: the primary contribution. Method/System, User Simulator, Dataset, Benchmark, Evaluation, Empirical Study, Survey. Reporting experiments does not turn a method into an evaluation paper.
- **Keywords / 关键词**: objects, contexts and functions. `keywords` stores objects/contexts; `implemented_capabilities` and `evaluated_capabilities` store function labels separately. Technical approaches and interaction duration remain optional filters.

`User/Partner Modeling` includes users, opponents, collaborators, other agents and groups. It is an object-level keyword, not a prerequisite for every social intelligence paper. A partner model may be explicit, probabilistic or latent if its target and role are identified.

## Functional labels / 能力标签

| Label | Positive condition / 标注条件 | Boundary / 边界 |
| --- | --- | --- |
| `State Tracking` | Maintain/update the same partner's beliefs, emotions, goals, preferences or knowledge across observations. 随新信息维护或更新同一伙伴的状态。 | Static inference and full-history retrospective reconstruction do not establish an online tracking mechanism. Simulated-state maintenance must not be presented as verified real-person state recovery. |
| `State Prediction` | Predict a future mental/goal/preference/trust state. 预测未来心理、目标、偏好或信任状态。 | Next-utterance or action prediction alone does not demonstrate future mental-state prediction. |
| `State-conditioned Decision` | A partner-state estimate changes action, question, response strategy or planning. 伙伴状态实际影响行动或策略。 | Merely outputting mental labels or conditioning on generic dialogue history is insufficient. |
| `Adaptation` | Feedback revises persistent user representations, prediction models, retrieval rules or policies. 反馈引起持续画像、模型、检索规则或策略的修正。 | Current-state filtering, fixed personalization and ordinary offline parameter training do not alone establish adaptation. |

All four are non-exclusive keywords. A benchmark may evaluate them without implementing the corresponding agent mechanism. Conversely, a method can implement a component without separately evaluating it.

四项可同时出现；实现能力与测评对象分别标注。没有标签表示没有充分标注依据，不表示“已证明不存在”。不把实现机制、测验成绩和真实交互效用合并成单一等级。

Additional **evaluation targets**: `State Understanding` (including snapshot/retrospective understanding), `Behavior Prediction`, `Response Simulation`, `Interaction Outcomes`, `Memory`. These allow static ToM, user-simulator fidelity, human studies and memory benchmarks to retain their actual research target without being forced into online tracking or mental-state prediction.

## Controlled vocabulary / 受控词表

<!-- VOCABULARY:START -->
| Field | Allowed values |
| --- | --- |
| `scenes` | `Cooperation & Coordination`, `Education & Tutoring`, `General & Cross-scenario`, `Open-ended Interaction`, `Persuasion & Negotiation`, `Recommendation & Sales`, `Support & Counseling`, `Task-oriented Assistance` |
| `type` | `Benchmark`, `Dataset`, `Empirical Study`, `Evaluation`, `Method`, `Survey`, `System`, `User Simulator` |
| `keywords` | `Affect`, `Belief`, `Common Ground`, `Culture`, `Embodied`, `Intention`, `Interaction Management`, `Multi-party`, `Norms & Morality`, `Personalization`, `Preference`, `Relationship & Role`, `Social Context`, `Social Memory`, `Social Perception`, `Trust`, `User/Partner Modeling` |
| `implemented_capabilities` | `Adaptation`, `State Prediction`, `State Tracking`, `State-conditioned Decision` |
| `evaluated_capabilities` | `Adaptation`, `Behavior Prediction`, `Interaction Outcomes`, `Memory`, `Response Simulation`, `State Prediction`, `State Tracking`, `State Understanding`, `State-conditioned Decision` |
| `approaches` | `Planning`, `Preference Optimization`, `RL`, `Retrieval`, `Reward Modeling`, `Self-play`, `Supervised Learning`, `User Simulation` |
| `horizon` | `Longitudinal`, `Multi-turn`, `Single-turn`, `Unspecified` |

<!-- VOCABULARY:END -->

`horizon` refers to actual interaction duration, not observed-history length, forecast steps, internal rollouts or deployment time. Use `Unspecified` unless the source establishes the duration. The detailed distinctions can be documented in the note without adding required fields.

`Social Context` means the model represents or uses roles, relationships, culture, norms or common ground to change reasoning/decisions. Merely collecting data in a culture or assigning a persona supports an appropriate context keyword, not automatically this capability. `approaches` describes core technical mechanisms, not every tool used in an experiment.

## Records, evidence and publication / 记录、证据与发布

1. A **draft** needs a unique ID, `title`, integer `year`, `venue`, a valid `paper_url`, `annotated_by` and `review_status: draft`. Classification arrays may be empty and `type` may be `null`. Start from [paper.example.json](paper.example.json) and import with `scripts/add_paper.py`; see [中文贡献指南](../CONTRIBUTING_CN.md) / [English guide](../CONTRIBUTING.md).
2. A published `auto_extracted` or `reviewed` record needs at least one scene, a valid type/horizon, and evidence for **every selected field/value** except `horizon: Unspecified`. Empty optional arrays require no evidence. Evidence has `field`, `value`, `source`, and a `quote` or `rationale`; new primary-source annotations should include `source_url` and source section/page.
3. For `source: abstract` or `source: tag_text`, `quote` must be an exact substring of that record's stored source text. Never infer functions from title, section, venue or generic words like “dynamic”. LLM extraction rejects unverifiable quotes and never edits bibliographic fields.
4. `draft` and `needs_review` are unpublished. `auto_extracted` entries are visible; review status is retained in metadata and is not rendered in the catalogue. `reviewed` requires a `reviewed_by` different from `annotated_by`. An `unclassified` legacy bibliography can remain browsable without keyword claims. Merging a draft does not publish it.
5. Every publication change should use the official landing page/year/venue, distinguishing main conference, Findings and Industry. Retain `preprint_url` optionally; `doi` is a bare identifier. Do not change stable IDs or existing note paths. Duplicate checks cover DOI, normalized title, publication URL and arXiv ID.
6. The original v1 labels/evidence remain in `legacy_classification`; `primary_section` is historical only. `source: legacy_annotation` is permitted solely for preserved annotations, not as evidence for a new label. Migration is not a new full-text or independent human review. New functional annotations retain exact abstract quotes; see [taxonomy_migration.json](taxonomy_migration.json). [publication_audit.json](publication_audit.json) is a separate bibliographic audit.

The [original-abstract audit](original_abstract_update.md) documents the latest source-backed reannotation pass. Updated records use verified publisher, preprint or author abstracts, preserve prior annotations in `classification_history`, and record original-source identity/version/hash in `abstract_provenance`. Each selected label has an exact abstract quote and character offsets. Unverified records retain their previous annotations and are listed separately in the audit; they must not be described as newly source-verified.

[原始摘要重标记录](original_abstract_update.md)列出本轮核验范围与待处理论文。新版标注仅使用已核验的出版方、预印本或作者原始摘要，保留旧标注历史，并保存来源身份、版本、哈希以及逐标签引句与字符位置。未完成核验的论文保留原标注，不计入本轮已核验数量。

## Display / 展示

```text
Scene: Support & Counseling
Type: Method
Keywords: User/Partner Modeling · Affect
Implemented: State Prediction · State-conditioned Decision
Evaluated: Interaction Outcomes
```

Scene lists and [INDEX.md](../INDEX.md) are generated from the same unique records. INDEX separates implemented functions, evaluated targets, work types and object/context keywords. Legacy filename prefixes do not determine placement.
