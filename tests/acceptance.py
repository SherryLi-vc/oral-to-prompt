"""Run at the project root. No imports from the project or its tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, subprocess, sys
cases=[]
def check(title,mode,status,search=False,delivery=False,context=True):
    cmd=[sys.executable, 'scripts/gate_final.py','--mode',mode]
    if context:
        data.write_text(json.dumps(record, ensure_ascii=False), encoding='utf-8')
        cmd+=['--meta-file',str(data),'--receipt-file',str(ticket),'--user-utterance-file',str(raw)]
    if mode!='pre-research':
        cmd+=['--draft-file',str(draft)]
    p=subprocess.run(cmd,text=True,capture_output=True,timeout=20)
    assert p.returncode==status,(title,p.stdout,p.stderr)
    assert 'Traceback' not in p.stderr
    if status!=2:
        d=json.loads(p.stdout)
        assert (d['ok'],d['research_allowed'],d['delivery_allowed'])==(not status,search,delivery),d
    assert 'case-private-827' not in p.stdout+p.stderr
    if ticket.exists():
        assert 'case-private-827' not in ticket.read_text()
    print(title, 'exit',p.returncode, 'search',search,'deliver',delivery)
    cases.append(title)

with TemporaryDirectory() as tmp:
    raw,data,ticket,draft=[Path(tmp)/x for x in ('user','record','decision','draft')]
    source='产品经理，专做企业采购系统。别搜。case-private-827'
    raw.write_text(source, encoding='utf-8')
    draft.write_text("""# 角色定位
你是企业采购系统产品经理。
# 任务背景
团队需要梳理采购流程。
# 总体目标
定位流程瓶颈。
# 具体需求
按环节整理已知问题。
# 输出风格
简短清单。
# 规则限制
不虚构任何用户数据。
回答前先核对：是否覆盖具体需求且未编造。
""",encoding='utf-8')
    record=dict(version=1,request_id='independent',lang='zh',clarify_state='not_needed',
                fork_label='企业采购系统',evidence='专做企业采购系统',research='run',missing_items=[])
    pre='pre-research'
    check('05', 'final',1,context=False)
    check('diagnostic','text-only',0,context=False)
    check('ban',pre,1)
    record.update(research='no_search', evidence='消费品增长')
    check('09 invented',pre,1)
    record.update(evidence='专做企业采购系统')
    check('no prior decision','final',1)
    assert not ticket.exists()
    check('no search route',pre,0)
    check('unchanged','final',0,delivery=True)
    check('no overwrite',pre,1)
    record.update(request_id='another')
    check('cross request','final',1)
    record.update(request_id='independent')
    raw.write_text(source+'新增条件',encoding='utf-8')
    check('stale text','final',1)
    raw.write_text(source,encoding='utf-8')
    record.update(version='1')
    check('invalid type',pre,2)
    record.update(version=1)
    ticket.write_text('{"stage":"pre-research","version":1}')
    check('partial receipt','final',1)
    ticket=Path(tmp)/'second'
    raw.write_text('产品经理，专做企业采购系统。case-private-827',encoding='utf-8')
    record.update(research='run')
    check('allow research',pre,0,search=True)
    check('missing research proof','final',1)
    record.update(fork_label='采购系统')
    check('changed branch','final',1)
    raw.write_text('英语老师，学校班主任',encoding='utf-8')
    record.update(request_id='semantic',fork_label='学校班主任',clarify_state='clarified',evidence='学校班主任')
    ticket=Path(tmp)/'third'
    check('semantic setup',pre,0,search=True)
    check('11 conflicting role','final',1)
    record.update(research='no_search')
    ticket=Path(tmp)/'fourth'
    check('no search setup',pre,0)
    check('11 conflicting role without research','final',1)
    print('Passed checks:',len(cases))

expected=Path('scripts/fixtures/testdata/v4_english_teacher_ok.md').read_text(encoding='utf-8')
p=subprocess.run([sys.executable, 'scripts/render.py', '--lang','zh','--input','docs/examples/parts.zh.json'],
                 text=True, capture_output=True, check=True)
assert p.stdout==expected
print('Rendered fixture matches independently authored reference')
