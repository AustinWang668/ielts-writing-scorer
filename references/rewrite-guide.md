# IELTS example rewrite guide

## Set the target

- Keep the original task score unchanged and visible in the conversation.
- Use the user's requested target band. If none is given after consent, use the original task estimate plus 1.0, capped at 9.0.
- Call the rewrite a **target-band example** or **example at approximately Band X level**. Do not promise that a certified examiner would award that score.
- Increase quality through clearer task fulfilment, organisation, precision, and control rather than ornamental vocabulary or unnecessarily complex sentences.

## Preserve and improve

- Preserve the writer's defensible central position and strongest ideas unless the user asks for a different stance.
- Replace unclear, irrelevant, unsupported, or inaccurate ideas when they prevent a complete response.
- Build an original response for the supplied task; do not produce a generic memorised template.
- Keep language natural for the target level. Do not fill the response with rare words, idioms, rhetorical flourishes, or repeated signposting merely to appear advanced.
- Do not copy long passages from external model answers.

## Apply task-specific rules

### Academic Task 1

- Use only information visible in the supplied chart, table, map, plan, process, or diagram.
- Include a clear overview, select and group key features, support comparisons with accurate data, and maintain a neutral register.
- Do not add causes, opinions, predictions, or a conventional argumentative conclusion unless the visual itself supports them.
- Aim for approximately 170-210 words unless the user requests another length.

### General Training Task 1

- Make the purpose clear, cover and extend every bullet point, and maintain a tone suited to the recipient.
- Use an appropriate greeting and sign-off. Add only plausible task-supporting details, and do not present invented personal details as facts about the user.
- Aim for approximately 170-210 words unless the user requests another length.

### Task 2

- Address every main part of the prompt, maintain a clear position, and develop a small number of relevant ideas with explanation and support.
- Use examples as illustrations, not as unverifiable research claims. Avoid invented statistics and named studies.
- Prefer clear paragraph purposes and logical progression over a fixed four-paragraph template.
- Aim for approximately 280-330 words unless the user requests another length.

## Validate the example

Before presenting the rewrite:

1. Re-check every task requirement and every source fact.
2. Confirm that the stance remains consistent from introduction to conclusion.
3. Remove avoidable grammar, spelling, collocation, reference, and punctuation errors.
4. Check that paragraph boundaries reflect idea structure.
5. Run `scripts/text_stats.py` on only the rewritten response and report the machine-estimated word count.
6. Ensure the language demonstrates the target level without becoming less natural or less precise.

## Present the rewrite and guidance

Use this structure:

```markdown
## 目标分数例文

- 原作文预估分：...
- 目标水平：约 Band ...
- 机器估算字数：...
- 改写策略：用一句话概括最重要的升级方向

### 完整例文

...

### 段落与写作指导

1. 第1段：作用与写法
2. 第2段：作用与写法
...

### 四项评分标准上的提升

| 评分项 | 原文主要限制 | 例文如何改进 |
| --- | --- | --- |
| Task Achievement/Response | ... | ... |
| Coherence and Cohesion | ... | ... |
| Lexical Resource | ... | ... |
| Grammatical Range and Accuracy | ... | ... |

### 改写总结

- 保留了什么：...
- 重点改了什么：...
- 你下次可以直接复用的三条方法：...
```

Quote the original only when comparing a specific change, and keep every quoted original excerpt exact. Explain methods the learner can transfer to a new task; do not tell the learner to memorise the example verbatim.
