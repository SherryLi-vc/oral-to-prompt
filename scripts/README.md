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
- research 取 run（需要调研）、pure_task（纯任务）、provided（已有说明书）、polish（润色）、no_search（用户禁止搜索）或 unresolved（拒答未锁定）。所有路径均运行 pre-research。只有成功且 research_allowed 为真才能检索。明确禁搜必须选择 no_search，脚本另对部分常见中英文禁搜词做兜底。别问与别搜分开判断。
- 前置回执只写版本、阶段、调研选择及原话和记录的 SHA-256 指纹，拒绝覆盖。指纹按读取后的文本及按键排序的 JSON 计算，换行按 Python 文本模式处理。final 重新核对原话、记录、回执及实际交付的六段正文。仅成功且 delivery_allowed 为真可交付。参数错误、无 JSON、异常退出均停止。
- 旧版裸参数不再足以交付。单独检查文稿用 python3 scripts/gate_final.py --mode text-only --draft-file draft.md。辅助脚本与 text-only 均无授权能力。
- 该回执是本地一致性记录。能改写全部文件的调用方可自行构造它。它无法证明原话身份、引用语义、真实检索、先后顺序或正文与角色一致。宿主负责限制工具调用并保留真实事件。用户同意、禁搜歧义和证据内容依然需要独立复核。

## 终稿检查和离线回归

--draft-file 只传六段正文，不含外层代码围栏和交付说明。六段各自必须有非空白内容。auto 按标题整套推导语种，规则限制最后必须以该语种的固定句结束，支持列表和末尾空行。正文检查只判非空，不判内容是否充分。

假占位检查覆盖收件人、主题、日期和 recipient、subject、date 的方括号或花括号形式。方括号后紧跟 (、[ 或 : 时按可能的 Markdown 链接或引用处理。此检查不解析完整 Markdown，也不能判断同名标签的语义。

在仓库根目录运行 python3 -m unittest discover -s tests -v。只使用 Python 标准库，无网络请求。

退出码 0 表示当前脚本检查通过，1 表示违反规则，2 表示参数或文件错误。通过不证明调研真实、已获用户确认或语义与原意一致。
