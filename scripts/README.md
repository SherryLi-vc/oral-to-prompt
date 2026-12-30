# 请求记录 v1 与离线门禁

在仓库根目录运行以下示例。示例用户明确指定分支且禁止搜索，所以两次命令应成功，只有第二次允许交付。

```bash
d=$(mktemp -d)
printf '%s\n' '英语老师，明确要 AI英语私教，教成人口语。别搜。' > "$d/user.txt"
echo '{"version":1,"request_id":"example-01","lang":"zh","clarify_state":"not_needed","fork_label":"AI英语私教","evidence":"教成人口语","research":"no_search","missing_items":[]}' > "$d/request.json"
python3 scripts/gate_final.py --mode pre-research --user-utterance-file "$d/user.txt" --meta-file "$d/request.json" --receipt-file "$d/decision.json"
python3 scripts/gate_final.py --mode final --user-utterance-file "$d/user.txt" --meta-file "$d/request.json" --receipt-file "$d/decision.json" --draft-file scripts/fixtures/testdata/v4_english_teacher_ok.md
```

## 记录与决策

- 宿主按轮次保留本次需求相关的用户原话，含后续确认。用 UTF-8 文件传入，勿混入模型自行补写的事实。记录和原话放在会话私有临时目录，结束后按宿主策略清理，不提交或写进公共日志。
- 记录只接受示例所列八个字段。version 为整数 1，request_id 为宿主给每次请求分配的非空字符串，lang 为 zh 或 en。CLI 重复声明的语言、状态和分支必须与记录一致。修改任一字段、用户原话或确认信息后重新做前置检查，使用新回执路径。仅修稿可沿用同一决定。
- clarify_state 为 pending 时阻断。clarified 需非空 fork_label 和确认原话 evidence。not_needed 需引用原话中的具体依据，命中分叉词表时 fork_label 也必须取自原话，不能仅用角色名。纯任务可用空标签。skipped 用于用户拒答，引用拒答原话，列明 missing_items，选择 unresolved 或 no_search。
- missing_items 是短语列表，无缺口用 []。每项须出现在终稿规则限制段，拒答时仍须写明执行者应索取。机器只核对字面出现。
- research 取 run（需要调研）、pure_task（纯任务）、provided（已有说明书）、polish（润色）、no_search（用户禁止搜索）、unresolved（拒答未锁定）或 inference_only（用户同意全推断）。所有路径均运行 pre-research。只有成功且 research_allowed 为真才能检索。明确禁搜必须选择 no_search，脚本另对部分常见中英文禁搜词做兜底。别问与别搜分开判断。
- 前置回执只写版本、阶段、调研选择及原话和记录的 SHA-256 指纹，拒绝覆盖。指纹按读取后的文本及按键排序的 JSON 计算，换行按 Python 文本模式处理。final 重新核对原话、记录、回执及实际交付的六段正文。仅成功且 delivery_allowed 为真可交付。参数错误、无 JSON、异常退出均停止。
- 旧版裸参数不再足以交付。单独检查文稿用 python3 scripts/gate_final.py --mode text-only --draft-file draft.md。辅助脚本与 text-only 均无授权能力。
- 该回执是本地一致性记录。能改写全部文件的调用方可自行构造它。它无法证明原话身份、引用语义、真实检索、先后顺序或正文与角色一致。宿主负责限制工具调用并保留真实事件。用户同意、禁搜歧义和证据内容依然需要独立复核。

## 终稿检查和离线回归

--draft-file 只传六段正文，不含外层代码围栏和交付说明。六段各自必须有非空白内容。auto 按标题整套推导语种，规则限制最后必须以该语种的固定句结束，支持列表和末尾空行。正文检查只判非空，不判内容是否充分。

假占位检查覆盖收件人、主题、日期和 recipient、subject、date 的方括号或花括号形式。方括号后紧跟 (、[ 或 : 时按可能的 Markdown 链接或引用处理。此检查不解析完整 Markdown，也不能判断同名标签的语义。

在仓库根目录运行 python3 -m unittest discover -s tests -v。只使用 Python 标准库，无网络请求。

退出码 0 表示当前脚本检查通过，1 表示违反规则，2 表示参数或文件错误。通过不证明调研真实、已获用户确认或语义与原意一致。

## 终稿复核与证据文件

从 v0.5.0 起，调研、全推断降级、角色表述需要解释或推断比例超过 20% 时，终稿需要独立复核。旧的 run 路径缺少证据会被阻断。第 11 项的角色否定和角色错配分别触发拒绝和复核。只有角色定位开头直接声明了原话里的分支，才按字面匹配。发现显式否定先改正文，不能用复核记录覆盖。

### 写稿

可选用程序生成固定标题和末句。输入只含六个字段的正文，不要自行加标题、代码围栏或固定收尾句。示例可从仓库根目录执行。

```bash
python3 scripts/render.py --lang zh --input docs/examples/parts.zh.json
```

stdout 是未加围栏的待核稿。用实际生成内容运行 final。修稿后重验，交付时才在正文外加一个 Markdown 围栏及调研说明。

### 调研路径

为 final 增加 --evidence-file "$d/evidence.json"。以下使用虚构域名演示结构，禁止作为真实调研材料。只保留必要摘录。

```json
{
  "sources": {
    "s1": {
      "url": "https://example.org/demo",
      "publisher": "Example",
      "excerpt": "纠错时可提供自然替代表达。"
    }
  },
  "claims": [
    {
      "section": "角色定位",
      "text": "提供自然替代表达",
      "kind": "source",
      "refs": {"s1": "提供自然替代表达"}
    }
  ]
}
```

- section 必须等于目标标题，text 逐字出现在该段。每个引用都要能在对应摘录中定位。source 恰有一个引用。synthesis 至少两个，发布者、域名和摘录须分别不同。机器不能证明不同网址互相独立，复核者仍需查转载与原文。
- user 的 text 必须在用户原话中，inference 表示推断，两者的 refs 都为空对象。推断比例为推断条数除以登记主张总数。禁止用重复条目稀释比例。run 至少要有一条可追溯的外部主张。未授权搜索时不接受外部主张。
- 调研失败且用户明确接受全推断骨架时，把同意原话加入输入，更新 evidence，选择 research 为 inference_only 并重新走前置流程。提交 sources 为空对象的证据包，至少包含一条 inference。未得到同意不得进入该路径。
- 来源只从本次宿主真实检索事件整理，脚本不下载、不执行 URL。复核者核对宿主事件、原文、引用支持关系、用户事实和推断是否混淆，尤其检查有没有漏登的主张。

### 审批记录

首次执行 final，如 results.assurance.review_status 为 required，退出 1 属于预期。取 review_id 和 required_checks，将用户原话、记录、实际正文和证据交给有权限的独立评阅者或用户核对。不得让生成者替自己签字。没有评阅条件时停在待复核状态，禁止声称通过。具体示例字段如下。

```json
{
  "review_id": "<本次返回的 review_id>",
  "reviewer": "<实际评阅人或宿主身份>",
  "decision": "approve",
  "checks": ["intent", "role", "coverage", "sources"]
}
```

intent 核对原意及禁令，role 核对身份与边界，coverage 核对缺项、遗漏和用户同意，sources 核对真实事件、来源独立性和支持关系。评阅通过后由宿主加 --review-file "$d/review.json" 原样重跑。不能在改稿后复用。review_id 绑定用户原话、请求记录、终稿和证据，不能鉴别签字人。宿主应把写入权限分开。not_reviewed 仅表示自动检查，approval_recorded 仅表示读取到匹配的审批记录。
