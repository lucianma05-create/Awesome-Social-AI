# Original-abstract reannotation / 原始摘要重标记录

This pass covered the existing **278** papers: **266** were reannotated from verified original abstracts; **12** remain unchanged pending source/identity checks. No new papers were added. Four incorrect paper links were corrected.

本轮处理现有 **278** 篇论文：**266** 篇已根据核验后的原始摘要重新标注，**12** 篇因来源或身份核验未完成而保留原记录。本轮没有新增论文，修正了 4 条错误论文链接。

Each updated record preserves the prior text and labels in `classification_history`, records source/version/hash in `abstract_provenance`, and stores exact quotes and character offsets in `classification_evidence`. Extraction was performed by the active assistant (`codex-source-reannotation`) and remains `auto_extracted`; it is not independent human review. Empty optional labels mean the abstract did not support them.

更新记录均保留旧摘要与旧标注；新标注保存原文来源、版本、哈希和逐标签引句及字符位置。标注由当前助手完成，仍为自动提取，不代表全文核验或独立人工复核。可选标签为空，仅表示摘要证据不足。

See the [machine-readable audit](original_abstract_update.json) for every accepted source, changed facet, link correction and pending retrieval attempt. / 完整来源、变更字段、链接修正与待处理原因见机器审计记录。

## Pending sources / 待核对来源

| Paper | Reason / 原因 |
| --- | --- |
| [A Systematic Framework for Designing and Evaluating Persuasive Systems](https://doi.org/10.1007/978-3-540-68504-3_15) | `access_blocked` · Springer 访问受限，未取得可核验原始摘要。 |
| [Measure Of Belief Change as an Evaluation of Persuasion](https://www.researchgate.net/publication/228964262_Measure_Of_Belief_Change_as_an_Evaluation_of_Persuasion) | `not_found` · 仅找到第三方页面，未取得出版方或作者原始摘要。 |
| [Persuasive Argumentation and Emotions- An Empirical Evaluation with Users](https://doi.org/10.1007/978-3-319-58071-5_50) | `access_blocked` · Springer 访问受限，替代原始来源未取得。 |
| [The Levers of Political Persuasion](https://www.science.org/doi/10.1126/science.aea3884) | `identity_ambiguous` · 出版方访问受限；相关预印本题名不同，版本关系待核对。 |
| [EvoEmo: Evolved Emotional Policies for Adversarial LLM Agents in Multi-Turn Price Negotiation](https://arxiv.org/abs/2502.07483) | `identity_ambiguous` · 旧 arXiv 链接指向数学论文；候选 EvoEmo 预印本题名不同，身份待核对。 |
| [A Comprehensive Survey of Computational Persuasion](https://dl.acm.org/doi/10.1145/3800687) | `identity_ambiguous` · 出版方访问受限；带 Must Read 前缀的预印本版本关系待核对。 |
| [Not All Information Brings Benefits- Personalization-Driven Agent Debate for Conversational Recommendation](https://doi.org/10.1145/3774904.3792152) | `access_blocked` · 出版方访问受限，未取得原始摘要。 |
| [Optimizing Multi-Turn Interactive Recommendation Agents via Generative Intrinsic Motivation](https://doi.org/10.1145/3774904.3792209) | `access_blocked` · 出版方访问受限，仅找到书目信息。 |
| [Human-level play in the game of Diplomacy by combining language models with strategic reasoning](https://doi.org/10.1126/science.ade9097) | `incomplete_abstract` · 找到作者 PDF，但当前文本提取未恢复摘要，需直接核对 PDF。 |
| [AI can help humans find common ground in democratic deliberation](https://doi.org/10.1126/science.adq2852) | `abstract_missing` · 出版方访问受限，作者论文页面没有摘要。 |
| [Social-IQ 2.0 Challenge- Benchmarking Multimodal Social Understanding](https://cmu-multicomp-lab.github.io/social-iq-2.0/) | `abstract_missing` · 项目页面未提供可单独核验的完整论文摘要。 |
| [Preference Tree with Look-Ahead: Training Goal-Oriented Dialogue with Virtual Patient](https://openreview.net/forum?id=fTVhWlzCuk) | `identity_ambiguous` · OpenReview 摘要未取得，相关不同题名稿件的版本关系待核对。 |
