# 贡献指南（Awesome Social AI）

**[简体中文](CONTRIBUTING_CN.md)** | **[English](CONTRIBUTING.md)**

欢迎推荐论文、补充中文笔记或修正信息。收录范围是**以对话为重点的交互式社会智能**：包括理解伙伴、情绪与信任、社会规范、互动决策、用户模拟和持续适应。中文笔记可选。

## 路径一：推荐论文（最简单）

打开 [推荐论文表单](https://github.com/lucianma05-create/Awesome-Social-AI/issues/new?template=recommend-paper.yml)，填写**标题、论文链接、简短收录理由**。代码链接可选。无需 Fork、Python 或分类标注。维护者查重、判断范围、整理分类后收录；提交推荐不代表已收录。

## 路径二：直接提交 PR

使用 **Python 3.10+**，无需第三方依赖。Fork、克隆仓库并创建分支；在仓库根目录执行以下步骤。

1. 在 `metadata/papers.json` 搜索标题、DOI、arXiv ID，避免重复。给已有论文补笔记或修正信息时，直接修改原记录。
2. 复制小型模板到临时文件：

   ```bash
   cp metadata/paper.example.json /tmp/my-paper.json
   ```

3. 编辑 `/tmp/my-paper.json`，替换论文 ID、标题、年份、会议/期刊、链接和 `annotated_by`（你的 GitHub 用户名）。论文 ID 使用唯一的小写字母、数字和连字符，例如 `short-paper-name-2026`。无代码或笔记时相应字段为 `null`。
4. 新记录保持 `review_status: "draft"`。尚未确定的 `scenes`、`keywords`、能力和证据可以留空，`type` 可以为 `null`；不要猜测。若已完成标注，按 [词表](metadata/KEYWORDS.md) 填写。
5. 预览并导入。工具会检查格式和重复记录，失败时不会写入目录：

   ```bash
   python scripts/add_paper.py /tmp/my-paper.json --dry-run
   python scripts/add_paper.py /tmp/my-paper.json
   python scripts/check_catalog.py --fix
   python scripts/check_catalog.py
   ```

6. 提交 `metadata/papers.json`、可选笔记和生成文件的改动；临时投稿文件不提交。推送到自己的 Fork，向 `main` 发起 PR。**草稿不进入公开目录，新增草稿时 README 和 INDEX 没有变化是正常的。**

维护者在 PR 中补齐分类和证据，由与标注者不同的人复核并填写 `reviewed_by`、改为 `reviewed`，再运行生成命令。若仍有争议，用 `needs_review` 保存到候选库，暂不公开。PR 合并不自动把草稿变成已发布记录。

## 分类怎样填写

| 内容 | 规则 |
| --- | --- |
| `scenes` | 场景可多选：说服与谈判、支持与辅导、推荐与销售、教学、合作、开放式交互、任务型助手、通用与跨场景。JSON 使用词表中的英文值。 |
| `type` | 主要贡献：系统、方法、用户模拟器、数据集、基准、测评、实证研究或综述。方法论文有实验不等于测评论文。 |
| `keywords` | 研究对象与情境，例如 `User/Partner Modeling`、`Affect`、`Trust`、`Norms & Morality`。不是每篇论文都必须包含用户建模。 |
| `implemented_capabilities` | 系统实际实现的 `State Tracking`、`State Prediction`、`State-conditioned Decision`、`Adaptation`，可多选。 |
| `evaluated_capabilities` | 实际测评的能力或对象。基准测试状态追踪，不代表其实现在线追踪模块。 |
| `approaches`、`horizon` | 可选技术路线及交互时长。没有明确时长证据时用 `Unspecified`。 |

公开记录中，每个已选值（除 `horizon: Unspecified`）都需要一条 `classification_evidence`。例如原摘要确实含有下列句子时：

```json
{"field": "implemented_capabilities", "value": "State Tracking", "source": "abstract", "quote": "tracks user goal progression throughout conversations", "source_url": "https://aclanthology.org/2026.tacl-1.38/"}
```

`quote` 必须出现在记录的 `abstract` 或 `tag_text` 中；引用论文正文时，`source` 填章节/页码，并附 `source_url`。空能力数组表示没有充分标注依据，不等于论文不具备该能力。`legacy_classification`、`primary_section` 和迁移记录是历史数据，新投稿不填写、不修改。

## 出版链接、笔记与检查

- 正式出版后，`paper_url`、`year`、`venue` 使用正式版本；区分主会、Findings、Industry。`preprint_url` 可保留预印本，`doi` 保存不带 URL 前缀的 DOI。不要因年份变化重建 ID 或重命名已有笔记。
- 中文笔记参考 [Example.md](Example.md)，在记录中设置 `summary_path`。新笔记推荐 `paper/<paper-id>.md`，旧文件名继续有效；文件名前缀不再决定分类。图片放 `image/`，笔记中使用相对链接。
- `python scripts/check_catalog.py` 严格检查元数据、重复论文、笔记覆盖、回归测试，以及 README/INDEX 同步；`--fix` 在校验和测试通过后重建两份 README 与 INDEX。CI 执行相同检查。
- 请勿直接修改生成的论文条目或索引。自动提取记录以 `auto_extracted` 发布，审核状态仅保存在元数据中；`draft`、`needs_review` 不发布。
- 推荐者不需要调用 LLM API。维护者的 `scripts/llm_tag_abstracts.py` 默认只预览；外部批处理须先明确模型、数量、费用和写入范围。旧的标题/规则分类与表格导入工具已禁止修改新格式。
