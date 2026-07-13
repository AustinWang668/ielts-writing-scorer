# IELTS Writing Scorer

[English](README.en.md) | 简体中文

一个面向 Codex 的 IELTS 写作评分、批注、训练与改写 Skill。它依据 IELTS 官方公开评分标准，对 Academic 和 General Training Writing Task 1、Task 2 进行严格估分，并提供可核验的原文证据、行内批注、个性化练习和可选的目标分数例文。

> 本项目提供的是 AI 非官方估分，不能替代认证 IELTS 考官成绩。

## 功能

- 覆盖 Academic Task 1、General Training Task 1 和 Task 2。
- 分别评估 Task Achievement/Response、Coherence and Cohesion、Lexical Resource、Grammatical Range and Accuracy。
- 检查字数、缺失题目或图表、低字数和模糊手写内容等边界情况。
- 所有错误举例必须精确匹配考生原文，避免虚构问题。
- 使用 `[G1]`、`[L1]`、`[CC1]`、`[TR1]` 等标记在原文中定位高影响问题。
- 根据本篇作文的前三项问题生成下一篇目标、微练习和提交前自查表。
- 计算单篇分数，以及 Task 2 双倍权重的完整 Writing 预估分。
- 评分后可按目标 Band 重写完整例文，并给出段落指导、四项提升说明和可复用总结。
- 提供包含 23 个官方样例索引的校准框架，可计算 MAE、准确命中率和 ±0.5 Band 命中率。
- 可按 JSON Schema 输出结构化评分，并校验字数、分数运算、原文哈希和证据精确匹配。
- Skill 本身不调用外部评分 API；辅助脚本可离线运行，且不需要第三方 Python 包。

## 环境要求

- Codex 桌面端、Codex CLI 或 Codex IDE 扩展。
- Python 3.10 或更高版本，用于确定性的字数统计与分数计算脚本。
- Git，仅在手动安装或更新时需要。

Codex 官方说明：Skill 是包含 `SKILL.md`、可选脚本和参考资料的目录；Codex 会自动检测 Skill 变更。参见 [Build skills](https://learn.chatgpt.com/docs/build-skills)。

## 安装

### 方法一：让 Codex 安装

在 Codex 中输入：

```text
$skill-installer 请从 https://github.com/AustinWang668/ielts-writing-scorer 安装这个 Skill
```

### 方法二：手动安装

Codex 官方推荐的用户级 Skill 目录是 `$HOME/.agents/skills`：

```bash
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/AustinWang668/ielts-writing-scorer.git \
  "$HOME/.agents/skills/ielts-writing-scorer"
```

Codex 通常会自动发现新 Skill。如果没有出现，请重启 Codex。

更新已安装版本：

```bash
git -C "$HOME/.agents/skills/ielts-writing-scorer" pull --ff-only
```

## 快速使用

可以显式调用 Skill：

```text
$ielts-writing-scorer 给这篇雅思大作文估分
```

也可以直接使用自然语言，Codex 会根据请求自动匹配：

```text
给这篇 Academic Task 1 估分，并指出最影响提分的三个问题。
```

```text
Score this IELTS Task 2 essay, then rewrite it at approximately Band 7.5.
```

### 推荐输入模板

```text
考试类型：Academic / General Training
任务：Task 1 / Task 2
反馈语言：中文（可选）
目标分数：7.5（仅改写时可选）

完整题目或图表：
[粘贴题目；Academic Task 1 请附图表、地图或流程图]

考生原文：
[粘贴作文]
```

### 计算两篇作文的 Writing 预估分

```text
$ielts-writing-scorer 请分别评估下面的 Task 1 和 Task 2，并计算完整 Writing 预估分。

Task 1 题目/图表：...
Task 1 原文：...

Task 2 题目：...
Task 2 原文：...
```

### 评分后改写

评分结束后，Skill 会询问是否需要目标分数例文。回复“需要”即可；未指定目标时，默认以原单篇预估分加 1.0 分为目标，最高不超过 Band 9。

也可以一次性要求：

```text
$ielts-writing-scorer 先严格评分，然后按 Band 7.5 重写完整例文，并给出段落指导和改写总结。
```

如果只想评分：

```text
$ielts-writing-scorer 只评分，不要重写。
```

### 原文批注与针对性训练

```text
$ielts-writing-scorer 严格评分，在原文中批注最重要的问题，然后根据这篇作文生成两个针对性练习和下一篇自查表。
```

默认只批注 3–8 个最影响分数的片段，避免重复整篇作文。如果需要逐句处理，可以明确要求“完整原文批注”。批注只插入编号标记，不会在证据文本中悄悄修改原句。

## 输入要求

| 任务 | 必需材料 | 最低字数 |
| --- | --- | ---: |
| Academic Task 1 | 完整图表、地图、平面图或流程图，以及考生原文 | 150 |
| General Training Task 1 | 完整书信题目与全部要点，以及考生原文 | 150 |
| Task 2 | 完整题目与考生原文 | 250 |

缺少题目或图表时，Skill 只诊断能够可靠判断的项目，不会虚构 Task Achievement/Response 或总分。低于最低字数不会套用虚构的固定扣分值，而会根据任务完成度和语言证据进行判断。

## 默认输出

1. 非官方预估分、合理浮动范围和机器字数。
2. 四项分数、档位判断、原文证据和扣分原因。
3. 最影响提分的三个问题。
4. 与原文精确匹配的语法、词汇、衔接和任务回应行内批注。
5. 根据本篇问题生成的三个目标、两个微练习和提交前自查表。
6. 用户同意后生成目标分数例文、段落指导、四项提升说明和改写总结。

单篇四项等权。完整 Writing 预估分按以下公式计算：

```text
(Task 1 + 2 × Task 2) ÷ 3
```

## 命令行工具

辅助脚本都只使用 Python 标准库。为了能从任意目录调用，先设置 Skill 的绝对路径：

```bash
SKILL_DIR="$HOME/.agents/skills/ielts-writing-scorer"
```

### 文本统计

```bash
python3 "$SKILL_DIR/scripts/text_stats.py" --task task-2 --input "/absolute/path/to/essay.txt" --pretty
```

`--task` 可选值：`academic-1`、`general-1`、`task-2`。

### 分数计算

计算单篇四项平均分：

```bash
python3 "$SKILL_DIR/scripts/band_score.py" task 7 7.5 7 6.5 --pretty
```

计算两篇加权 Writing 预估分：

```bash
python3 "$SKILL_DIR/scripts/band_score.py" writing --task1 6.5 --task2 7.0 --pretty
```

脚本只接受 0–9 范围内的整分或半分，并正确处理 `.25`、`.75` 舍入边界。

### 结构化评分 JSON

明确要求“输出 JSON”“机器可读结果”或“批量处理”时，Skill 会按 [`schemas/score-result.schema.json`](schemas/score-result.schema.json) 返回结构化结果。单篇使用 `single-task`，两篇合成分使用 `full-writing`。每条证据包含原文片段和出现序号，结果还记录原文 SHA-256，便于审计时确认评分与原文没有错位。

验证单篇结果：

```bash
python3 "$SKILL_DIR/scripts/validate_score_json.py" \
  --result "/absolute/path/to/result.json" \
  --response "/absolute/path/to/essay.txt" \
  --pretty
```

完整 Writing 改用 `--task1-response` 和 `--task2-response`。验证器会复算字数、四项平均分、Task 2 双倍权重，并确认所有证据和批注都能在对应原文中精确找到。返回码为 `0` 表示通过，`1` 表示内容校验失败，`2` 表示输入文件错误。

### 官方样例校准

仓库在 [`evals/official-sources.json`](evals/official-sources.json) 中记录了 23 个官方公开样例的来源、页码和公布 Band，但不会重新分发完整题目、考生作文或考官评语。

准备本地预测文件后运行：

```bash
python3 "$SKILL_DIR/scripts/eval_results.py" \
  --predictions /path/to/predictions.json \
  --require-complete \
  --require-evidence-files \
  --minimum-within-half 0.75 \
  --pretty
```

详细流程参见 [`evals/README.md`](evals/README.md)。脚本会输出平均绝对误差、完全命中率、±0.5 Band 命中率、分任务结果和原文证据精确匹配状态。

## 评分依据与限制

评分参考资料位于 [`references/`](references/)，主要依据：

- [IELTS Writing preparation and marking overview](https://ielts.org/take-a-test/preparation-resources/writing-test-resources)
- [IELTS Academic Writing format](https://ielts.org/take-a-test/test-types/ielts-academic-test/ielts-academic-format-writing)
- [British Council Writing Band Descriptors](https://takeielts.britishcouncil.org/sites/default/files/ielts_writing_band_descriptors.pdf)

项目中的评分说明是对公开标准的原创释义，不是官方评分描述全文。Academic Task 1 不会补充图表中不存在的数据；没有外部证据时不会指控抄袭或背诵模板；目标分数例文也不保证正式考试获得相同成绩。

## 隐私与安全

评分不需要姓名、准考证号、学校、邮箱或联系方式。提交手写照片前请裁剪或遮盖这些信息；不要把真实考生作文、评分 JSON 或本地预测文件提交到公开仓库。脚本默认在本地运行，不会将作文发送给外部评分 API。安全问题请通过 GitHub 的私密漏洞报告渠道提交，详见 [`SECURITY.md`](SECURITY.md)。

## 项目结构

```text
ielts-writing-scorer/
├── SKILL.md
├── agents/openai.yaml
├── evals/
│   ├── README.md
│   ├── official-sources.json
│   └── predictions.example.json
├── references/
│   ├── coaching-guide.md
│   ├── scoring-guide.md
│   ├── task-checklists.md
│   └── rewrite-guide.md
├── schemas/
│   └── score-result.schema.json
└── scripts/
    ├── band_score.py
    ├── eval_results.py
    ├── text_stats.py
    └── validate_score_json.py
```

## 参与贡献

欢迎提交 Issue 或 Pull Request。修改评分规则时，请引用 IELTS 官方公开材料；修改脚本时，请同时覆盖合法输入、非法分数和舍入边界，并确保不会把 AI 估分表述为官方成绩。

## 许可证

[MIT License](LICENSE)
