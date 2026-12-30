'use strict';
const headings = ['角色定位','任务背景','总体目标','具体需求','输出风格','规则限制'];
const examples = [
  ['英语陪练','你是我的英语口语老师。','我想练习日常对话，说英语时更自然。','让我能独立说完一段生活中的对话。','先问我想练哪种场景，每次只问一句。等我说完，挑一个最值得改的地方，教我更自然的说法。','像朋友聊天一样。用英语对话，用中文解释。','先了解我的水平，别替我回答。'],
  ['整理发票','你是帮我整理发票的助手。','我手上有这周的发票，想弄清楚每笔钱花在哪儿。','整理一张容易核对的表，算出总金额。','先问我日期范围，等我提供发票。按日期、商家、金额列出每一笔，同一张发票只算一次。','先给表格，再列总金额和需要我确认的地方。','看不清的金额先留空，提醒我核对，别把它算进总额。'],
  ['会议待办','你是帮我整理会议记录的助手。','会后，我想让大家一眼看清接下来该做什么。','把会上说定的事整理成待办清单。','请我提供会议记录。逐项找出要做的事、谁来做、什么时候做完。没有说定的事情单独列出。','一件事写一行，按截止日期从早到晚排。','谁负责、哪天完成，如果会上没说，就写“待确认”。']
];
const end = '回答前先核对：是否覆盖具体需求且未编造。';
const repo = 'https://github.com/SherryLi-vc/oral-to-prompt.git';
const tools = [
  ['git clone '+repo+' ~/.agents/skills/oral-to-prompt','重新打开 Codex，输入 $oral-to-prompt，再说出你的想法。'],
  ['git clone '+repo+' ~/.claude/skills/oral-to-prompt','重新打开 Claude Code，输入 /oral-to-prompt，再说出你的想法。'],
  ['gemini skills install '+repo,'在 Gemini CLI 里说“帮我写一段提示词”，再告诉它你想做什么。']
];
const byId = id => document.getElementById(id);
function select(group, display) {
  const buttons = [...document.querySelectorAll(group+' button')];
  function change(index) {
    buttons.forEach((button,i) => button.setAttribute('aria-pressed',String(index===i)));
    byId('manual').hidden=true;
    display(index);
    byId('status').textContent = '';
  }
  buttons.forEach((button,i) => button.addEventListener('click',()=>change(i)));
  change(0);
}
select('.choices',index=>{
  const [title,...lines] = examples[index];
  lines[5]+='\n'+end;
  byId('example-name').textContent=title;
  const result=byId('result');
  result.replaceChildren(...headings.map((heading,i)=>{
    const row=document.createElement('div');
    row.className='row';
    const label=document.createElement('strong');
    label.textContent=heading;
    const body=document.createElement('span');
    body.textContent=lines[i];
    row.append(label,body);
    return row;
  }));
  result.dataset.copy=headings.map((h,i)=>'# '+h+'\n'+lines[i]).join('\n\n');
});
select('.tools',index=>{
  byId('command').textContent=tools[index][0];
  byId('how').textContent=tools[index][1];
});
let timer;
const statusBox=byId('status');
document.querySelectorAll('.copy').forEach(button=>{
  button.addEventListener('click',async()=>{
    const target=byId(button.dataset.target);
    const value=target.dataset.copy||target.textContent;
    if(!value) return;
    clearTimeout(timer);
    byId('manual').hidden=true;
    button.disabled=true;
    statusBox.className='';
    statusBox.textContent='正在复制…';
    try {
      await navigator.clipboard.writeText(value);
      statusBox.textContent=target.id==='result'?'已复制六段提示词':'已复制安装命令';
    } catch {
      if(target.id==='result'){
        const manual=byId('manual');
        manual.hidden=false;
        manual.value=value;
        manual.focus();
        manual.select();
      } else {
      const range=document.createRange();
      range.selectNodeContents(target);
      const selection=window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      }
      statusBox.className='error';
      statusBox.textContent='已选中文字，请手动复制';
    } finally {
      button.disabled=false;
      timer=setTimeout(()=>{statusBox.textContent='';},2600);
    }
  });
});
