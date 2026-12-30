![oral-to-prompt](docs/site/cover.svg)

**简体中文**　·　[English](README.md)　·　[更多例子](docs/examples/)　·　[下载安装包](https://github.com/SherryLi-vc/oral-to-prompt/releases/latest)

## 把一句话，写成好提示词

提示词就是你交给 AI 的一段说明。装好这个小工具，像平时说话一样告诉助手你想做什么，它就会帮你写成六段。看过之后，你再决定要不要拿去用。

> 帮我写个提示词，陪我练日常英语口语。

如果你只说“英语老师”，助手会先问你想练口语，还是准备考试。说清楚之后，你会得到类似下面的内容。

| 六段说明 | 写给助手的话 |
| --- | --- |
| 角色定位 | 你是我的英语口语老师。 |
| 任务背景 | 我想练习生活中用得上的对话。 |
| 总体目标 | 让我能自己说完一段对话。 |
| 具体需求 | 先问我想练哪种场景。一次只问一句，等我回答。 |
| 输出风格 | 像朋友聊天一样。等我说完，再教我一种更自然的说法。 |
| 规则限制 | 先了解我的水平，别替我回答。 |

这里是简短示意。[下载带演示的源码](https://github.com/SherryLi-vc/oral-to-prompt/archive/refs/heads/main.zip)，解压后打开 `docs/site/index.html`，可以换例子、复制完整提示词。演示页不用联网，也不会读取你的文件。

## 怎么装

选你常用的助手，复制它下面的命令，粘贴到电脑的终端里运行。装好后重新打开助手。

**Codex**　输入 `$oral-to-prompt`，接着说出你的想法。

```sh
git clone https://github.com/SherryLi-vc/oral-to-prompt.git ~/.agents/skills/oral-to-prompt
```

**Claude Code**　输入 `/oral-to-prompt`，接着说出你的想法。

```sh
git clone https://github.com/SherryLi-vc/oral-to-prompt.git ~/.claude/skills/oral-to-prompt
```

<details>
<summary>不会用终端，或用的是其他助手？</summary>

[下载安装包](https://github.com/SherryLi-vc/oral-to-prompt/releases/latest)，解压后把整个 `oral-to-prompt` 文件夹放到助手的技能目录。保留里面的 `SKILL.md` 和 `scripts` 文件夹。只在一个项目里用，就放到项目的 `.agents/skills/` 或 `.claude/skills/`。

Gemini CLI 也可运行 `gemini skills install https://github.com/SherryLi-vc/oral-to-prompt.git`。Cursor、OpenCode 等支持 [Agent Skills](https://agentskills.io/specification) 的工具，请按各自的安装说明选择目录。

</details>

## 有哪些事要留意

- **它只写说明。** 比如你要整理发票，它会帮你写清楚怎么整理，不会自己打开邮箱。
- **缺什么就问什么。** 如果你暂时不想回答，可以让它把要补问的事写进最后一段。
- **不想上网查，就说“别搜”。** 涉及专业岗位时，助手可能查公开资料。用到的资料需要有人核对。
- **别写进隐私。** 你的话会交给你选的助手处理。不要粘贴密码、客户名单或真实票据。

<details>
<summary>维护者使用的检查命令</summary>

需要 Python 3.9 或更新版本，无须另外安装 Python 包。下面的例子不需要上网。

```bash
d=$(mktemp -d)
printf '%s\n' '英语老师，明确要 AI英语私教，教成人口语。别搜。' > "$d/user.txt"
echo '{"version":1,"request_id":"example-01","lang":"zh","clarify_state":"not_needed","fork_label":"AI英语私教","evidence":"教成人口语","research":"no_search","missing_items":[]}' > "$d/request.json"
python3 scripts/gate_final.py --mode pre-research --user-utterance-file "$d/user.txt" --meta-file "$d/request.json" --receipt-file "$d/decision.json"
python3 scripts/gate_final.py --mode final --user-utterance-file "$d/user.txt" --meta-file "$d/request.json" --receipt-file "$d/decision.json" --draft-file scripts/fixtures/testdata/v4_english_teacher_ok.md
```

只有检查通过并明确允许交付时，才可以使用结果。程序不能替人判断资料真假。

</details>

[检查方法](scripts/README.md) · [测试说明](docs/uat-summary.md) · [一起改进](CONTRIBUTING.md) · [报告问题](SECURITY.md) · [更新记录](CHANGELOG.md) · [MIT 许可](LICENSE)
