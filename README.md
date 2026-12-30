![oral-to-prompt](docs/site/cover.svg)

**[简体中文](README.zh-CN.md)**　·　[Examples](docs/examples/)　·　[Download](https://github.com/SherryLi-vc/oral-to-prompt/releases/latest)

把一句话写成六段清楚的提示词，复制给 AI 助手就能用。

Tell your AI assistant what you want in everyday words. This skill turns your idea into six short instructions you can read, edit and reuse. You decide when to run the task.

## Try a sentence

> Help me write a prompt for practicing everyday English.

If you just say “English teacher,” the assistant may ask whether you want to practice conversation or prepare for an exam. Once that’s clear, you get something like this.

| Part | Example |
| --- | --- |
| Role | Be my English conversation tutor. |
| Background | I want to feel comfortable speaking in everyday situations. |
| Objective | Help me finish a short conversation on my own. |
| Requirements | Ask which situation to practice. Ask one question and wait for my answer. |
| Output Style | Keep it friendly. Give one natural alternative after I finish. |
| Constraints | Ask about my level first. Let me answer for myself. |

This is a short preview. [See a complete prompt](docs/examples/06-english-heading-set.md) or [download the project](https://github.com/SherryLi-vc/oral-to-prompt/archive/refs/heads/main.zip) and open `docs/site/index.html` for an offline demo in Chinese.

## Install

Choose one command. After installing, reopen your assistant.

**Codex** · Type `$oral-to-prompt` followed by your request.

```sh
git clone https://github.com/SherryLi-vc/oral-to-prompt.git ~/.agents/skills/oral-to-prompt
```

**Claude Code** · Type `/oral-to-prompt` followed by your request.

```sh
git clone https://github.com/SherryLi-vc/oral-to-prompt.git ~/.claude/skills/oral-to-prompt
```

<details>
<summary>Other assistants and manual installation</summary>

Gemini CLI users can run `gemini skills install https://github.com/SherryLi-vc/oral-to-prompt.git`. For Cursor, OpenCode or another [Agent Skills](https://agentskills.io/specification) host, copy the whole folder into its skills directory. Keep the folder name `oral-to-prompt`, with `SKILL.md` and `scripts/` together. For project-only use, choose the project’s `.agents/skills/` or `.claude/skills/` directory.

</details>

## What happens to my words?

The skill runs inside the assistant you choose. Leave out passwords and private records. For a professional role it may look up public information. Say “don’t search” to skip that step. Missing personal details should be requested, never guessed. Review the result before you use it.

## For maintainers

Checks use Python 3.9+ and its standard library. Research and unclear role matches need independent review. The scripts can compare text and records, but cannot verify a person’s identity or the truth of a source.

<details>
<summary>Run an offline check on a sample request</summary>

```bash
d=$(mktemp -d)
printf '%s\n' '英语老师，明确要 AI英语私教，教成人口语。别搜。' > "$d/user.txt"
echo '{"version":1,"request_id":"example-01","lang":"zh","clarify_state":"not_needed","fork_label":"AI英语私教","evidence":"教成人口语","research":"no_search","missing_items":[]}' > "$d/request.json"
python3 scripts/gate_final.py --mode pre-research --user-utterance-file "$d/user.txt" --meta-file "$d/request.json" --receipt-file "$d/decision.json"
python3 scripts/gate_final.py --mode final --user-utterance-file "$d/user.txt" --meta-file "$d/request.json" --receipt-file "$d/decision.json" --draft-file scripts/fixtures/testdata/v4_english_teacher_ok.md
```

</details>

[Host setup and review](docs/review.md) · [Tests](docs/uat-summary.md) · [Contribute](CONTRIBUTING.md) · [Report a concern](SECURITY.md) · [Changes](CHANGELOG.md) · [MIT license](LICENSE)
