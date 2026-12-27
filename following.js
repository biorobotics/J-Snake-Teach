const fPanel=document.createElement('section')
window.operatorId=crypto.randomUUID()
setInterval(()=>{if(s?.following&&(Object.keys(s.following.shadow).length||Object.keys(s.following.anchor).length))fetch('/action',{method:'POST',body:JSON.stringify({op:'heartbeat',owner:window.operatorId})}).catch(()=>{})},500)
document.querySelector('main').firstElementChild.after(fPanel)
const limits=[['alpha','跟随系数 α',.2],['deadband','死区 °',.3],['velocity','最大 °/s',35],['increment','单步 °',.7],['error','最大误差 °',12],['position','位置 ±°',90]]
fPanel.innerHTML=`
<style>
#pf{font-weight:700;color:#126a69}.fault{color:#b12b32!important}
#params{display:flex;gap:12px;flex-wrap:wrap;margin:8px 0}
#params input{display:block;width:110px;padding:5px}
#jointlist{display:flex;gap:6px;flex-wrap:wrap}#jointlist label{background:#edf4f6;padding:5px;border-radius:6px}
#jointlist label:has(:checked){background:#bbefe6}
dialog{border:1px solid #bbcfd8;border-radius:16px;color:#18384c;max-width:95%;padding:24px}dialog::backdrop{background:#09233670}
dialog input[type=number]{width:100px}summary{cursor:pointer;color:#0d635b;font-weight:600}
#faultStop{background:#ab2d39;color:white}
</style>
<div class="line"><h2 style="margin:0">位置跟随</h2>
<select id="pfMode"><option value="readonly">只读</option><option value="shadow">Shadow Following · 影子跟随</option><option value="hardware" disabled>HEBI Position · POS</option></select>
<span id="pf"></span><button id="anchorOpen" style="margin-left:auto">Anchor 独立窗口</button>
<button id="faultStop" onclick="send({op:'estop'})">停止发送 / Stop TX</button></div>
<div class="note">HEBI Position 会发送关节位置。软件停止不能替代硬件急停。</div>
<fieldset id="settings" disabled><div id="params">${limits.map(([k,n,v])=>'<label>'+n+'<input type="number" step="any" id="f_'+k+'" value="'+v+'"></label>').join('')}</div>
<div class="line"><b>Reaching</b><button id="all">全选可用关节</button><button id="none">清空</button></div><div id="jointlist"></div></fieldset>
<div class="line" style="margin-top:10px">
<button id="ready">① 准备示教</button><button id="enable" class="on">② 启用跟随</button><button id="stop">停止示教</button><button id="clear">复位至只读</button>
<button id="demoLog">开始记录</button><label><input type="checkbox" id="ghost" checked> 紫色目标叠加</label></div>
<div id="exportPath" class="note"></div>
<details style="margin-top:10px"><summary>16 关节 · 实测与预览明细</summary>
<table><thead><tr><th>模块</th><th>实测 °</th><th>影子 °</th><th>误差 °</th><th>速度 °/s</th><th>状态</th><th>限位</th></tr></thead><tbody id="jointRows"></tbody></table></details>
<dialog id="anchorBox"><h2>Anchor · 独立设定</h2>
<p>JTA-001 至 JS-003 不参与位置跟随。每行单独应用或释放。</p>
<table><thead><tr><th>模块</th><th>实测 ° / Nm</th><th>类型</th><th>输入</th><th>预览</th><th>操作</th></tr></thead><tbody id="anchorRows"></tbody></table>
<p class="note">位置 ±90°，力矩 ±10 Nm，仅为输入预览范围。力矩不驱动模型，不代表硬件许可值。</p>
<p id="aStatus"></p><div class="line"><button onclick="send({op:'stop'})">停止所有预览</button><button onclick="$('anchorBox').close()">返回示教页</button></div></dialog>`
const rad=Math.PI/180,deg=x=>x==null?'—':(x/rad).toFixed(2)
function setupJoints(names){
 $('jointlist').innerHTML=names.slice(0,12).map(n=>'<label><input type="checkbox" value="'+n+'">'+n+'</label>').join('')
 $('anchorRows').innerHTML=names.slice(12).reverse().map(n=>`<tr><td>${n}</td><td id="read${n}"></td><td><select id="kind${n}" onchange="$('val${n}').value=''"><option value="pos">位置 °</option><option value="torque">力矩 Nm</option></select></td><td><input id="val${n}" type="number" step=".1"></td><td id="set${n}"></td><td><button onclick="applyAnchor('${n}')">应用</button> <button onclick="send({op:'release',joint:'${n}'})">释放</button></td></tr>`).join('')
}
function applyAnchor(n){
 const kind=$('kind'+n).value,x=$('val'+n).valueAsNumber
 if(!Number.isFinite(x)){err='请输入有效数值';return}
 send({op:'anchor',joint:n,kind,value:kind=='pos'?x*rad:x})
}
$('anchorOpen').onclick=()=>$('anchorBox').showModal()
const picks=()=>Array.from(document.querySelectorAll('#jointlist input'))
$('all').onclick=()=>picks().forEach(e=>e.checked=true)
$('none').onclick=()=>picks().forEach(e=>e.checked=false)
$('pfMode').onchange=()=>{if($('pfMode').value=='readonly')send({op:'clear'})}
$('ready').onclick=()=>send({op:'ready',mode:$('pfMode').value,selected:picks().filter(e=>e.checked).map(e=>e.value),params:Object.fromEntries(limits.map(([k])=>[k,$('f_'+k).valueAsNumber*(k=='alpha'?1:rad)]))})
$('enable').onclick=()=>{if(!s.following.hardware||confirm('Send live joint positions? 确认发送实机位置？'))send({op:'enable'})}
$('stop').onclick=()=>send({op:'stop'})
$('clear').onclick=()=>{$('pfMode').value='readonly';send({op:'clear'})}
$('demoLog').onclick=()=>record('hebi')
function updatePF(){
 const f=s.following,live=s.age<=.1,active=f.state=='S1'||f.state=='S2'
 if(!picks().length)setupJoints(f.names)
 $('pfMode').querySelector('[value=hardware]').disabled=!f.available
 if(active)$('pfMode').value=f.hardware?'hardware':'shadow'
 $('pfMode').disabled=active
 $('settings').disabled=$('pfMode').value=='readonly'||f.state!='S0'
 $('ready').disabled=$('settings').disabled||!live||!picks().some(e=>e.checked)
 $('enable').disabled=f.state!='S1'||!live
 $('pf').className=f.state=='S3'?'fault':''
 $('pf').textContent=f.state+' · '+f.reason+'  '+(live?f.hz.toFixed(1)+' Hz':'无新鲜反馈')
 $('demoLog').textContent=s.logs.includes('hebi')?'停止记录并导出 CSV':'开始记录'
 $('demoLog').disabled=!live&&!s.logs.includes('hebi')
 $('exportPath').textContent=s.export||''
 $('aStatus').textContent=err||$('pf').textContent
 $('jointRows').innerHTML=f.names.map((n,i)=>{
 let q=s.joints[i],v=f.shadow[n],a=f.anchor[n]
 if(i>=12){
 $('read'+n).textContent=(q?.toFixed(2)??'—')+' / '+fmt(s.imu.find(r=>r[0]==n)?.[2])
 $('set'+n).textContent=a?(a.kind=='pos'?deg(a.value)+'°':a.value.toFixed(3)+' Nm'):'—'
 }
 let state=i>=12?'Anchor':active&&f.selected[i]?f.state=='S1'?'准备':'跟随':'排除'
 if(f.sent[n]!=null)state='POS TX '+deg(f.sent[n])+'°'
 let lim=f.selected[i]?f.params.position/rad:90
 return '<tr>'+[n,q?.toFixed(2)??'—',deg(v),v==null?'—':(q-v/rad).toFixed(2),deg(f.velocity[n]),state,!live?'过期':Math.abs(q)>lim?'超限':f.state=='S3'&&f.reason.startsWith(n)?'停止':'范围内'].map(x=>'<td>'+x+'</td>').join('')+'</tr>'
 }).join('')
}
function drawPreview(proj){
 if(!$('ghost').checked||!s.overlay.length)return
 ctx.setLineDash([7,6])
 let p=s.overlay.map(pt=>proj(axes.map(k=>pt[k])))
 for(let i=1;i<p.length;i++)line(p[i-1],p[i],'#732fc6',4)
 ctx.setLineDash([])
}
;(()=>{
const map={
 "示教台": "Teaching Studio",
 "正在连接本机服务": "Connecting to local service",
 "MuJoCo 模拟": "MuJoCo simulation",
 "实机记录回放": "Hardware log replay",
 "连接实机 · 默认只读": "Connect hardware · Initially read only",
 "断开采集": "Disconnect",
 "多个传感器用英文逗号分隔": "Comma-separated IP addresses",
 "关节镜像 · JS-003 固定参考系": "Joint view · Fixed JS-003 frame",
 "橙色为尾部，粉色为 JS-004，红点为蛇头质心": "Orange: tail · Pink: JS-004 · Red dot: head center of mass",
 "锚定段与下游关节": "Anchor and first downstream joint",
 "模块": "Module",
 "角度 °": "Angle (°)",
 "力矩 Nm": "Torque (Nm)",
 "IMU 显示传感器模长。缺失值显示为 —，不判定滑移。": "IMU columns show magnitudes. A dash indicates missing data. Slip is not evaluated.",
 "随动示教 · 仅仿真": "Hand guidance · Simulation only",
 "关节刚度": "Joint stiffness",
 "关节阻尼": "Joint damping",
 "重力与偏置补偿": "Gravity and bias compensation",
 "复位": "Reset",
 "按住红点拖动，在当前平面施加模拟牵引力。松开后参考姿态停止更新。实机 POS 模式可发位置。": "Drag the red dot to apply a simulated pull in the selected plane. Release to freeze the reference pose. POS can actuate hardware.",
 "数据记录": "Data logging",
 "切换模式或退出前先停止录制。关闭网页不会终止后台采集。": "Stop logging before switching modes or exiting. Closing this page leaves logging active.",
 "ATI · 传感器原始计数": "ATI · Raw sensor counts",
 "本机服务不可用": "Local service unavailable",
 "Live · POS 可驱动电机": "Live · POS can actuate motors",
 "理想固定 · 不下发实机命令": "Fixed base · No motor commands",
 "数据过期": "Stale data",
 "等待数据": "Waiting for data",
 "停止 ": "Stop ",
 "开始 ": "Start ",
 "模拟拉力": "simulated force",
 "模拟关节": "simulated joints",
 " 帧": " frames",
 "模拟蛇头力 N": "Simulated head force (N)",
 "过期": "Stale",
 "异常": "Fault",
 "正常": "OK",
 "暂无 ATI 数据": "No ATI data",
 "服务连接中断": "Service disconnected",
 "跟随系数 α": "Follow gain α",
 "死区 °": "Deadband (°)",
 "最大 °/s": "Max rate (°/s)",
 "单步 °": "Step limit (°)",
 "最大误差 °": "Max error (°)",
 "位置 ±°": "Position (±°)",
 "位置跟随": "Position Following",
 "只读": "Read only",
 "Shadow Following · 影子跟随": "Shadow Following",
 "Hardware Following · 未验证，锁定": "Hardware Following · Locked, unverified",
 "Anchor 独立窗口": "Anchor panel",
 "停止发送 / Stop TX": "Stop TX",
 "HEBI Position 会发送关节位置。软件停止不能替代硬件急停。": "HEBI Position sends real position commands. Software stop is not an emergency stop.",
 "全选可用关节": "Select all eligible joints",
 "清空": "Clear",
 "① 准备示教": "1. Prepare",
 "② 启用跟随": "2. Enable following",
 "停止示教": "Stop teaching",
 "复位至只读": "Reset to read only",
 "开始记录": "Start recording",
 "紫色目标叠加": "Show target overlay in purple",
 "16 关节 · 实测与预览明细": "16 joints · Measurements and preview",
 "实测 ° / Nm": "Measured (° / Nm)",
 "实测 °": "Measured (°)",
 "影子 °": "Shadow (°)",
 "误差 °": "Error (°)",
 "速度 °/s": "Speed (°/s)",
 "状态": "Status",
 "限位": "Limits",
 "Anchor · 独立设定": "Anchor · Independent settings",
 "JTA-001 至 JS-003 不参与位置跟随。每行单独应用或释放。": "JTA-001 through JS-003 are excluded from position following. Apply or release each preview independently.",
 "类型": "Type",
 "输入": "Input",
 "预览": "Preview",
 "操作": "Actions",
 "位置 ±90°，力矩 ±10 Nm，仅为输入预览范围。力矩不驱动模型，不代表硬件许可值。": "Preview ranges only: ±90° and ±10 Nm. Torque entries do not drive the model. These ranges are not hardware limits.",
 "停止所有预览": "Stop all previews",
 "返回示教页": "Back to teaching",
 "位置 °": "Position (°)",
 "应用": "Apply",
 "释放": "Release",
 "请输入有效数值": "Enter a valid number",
 "无新鲜反馈": "No fresh feedback",
 "停止记录并导出 CSV": "Stop and export CSV",
 "准备": "Ready",
 "跟随": "Following",
 "排除": "Excluded",
 "超限": "Exceeded",
 "停止": "Stopped",
 "范围内": "Within limits"
}
const keys=Object.keys(map).sort((a,b)=>b.length-a.length)
const button=document.createElement('button')
button.id='language'
document.querySelector('header').append(button)
const original=new WeakMap()
const placeholder=$('ips').placeholder
let english=localStorage.getItem('jSnakeLanguage')==='en'
function translate(){
 const walker=document.createTreeWalker(document.documentElement,NodeFilter.SHOW_TEXT)
 while(walker.nextNode()){
   const n=walker.currentNode
   if(['SCRIPT','STYLE','BUTTON'].includes(n.parentNode.tagName)&& (n.parentNode===button||n.parentNode.tagName!=='BUTTON'))continue
   if(n.parentNode.id==='path'||n.parentNode.id==='exportPath')continue
   const old=original.get(n)
   if(old&&n.data===old.en){if(!english)n.data=old.zh;continue}
   if(!english||!/[\u4e00-\u9fff]/.test(n.data))continue
   const zh=n.data
   let en=zh
   for(const k of keys)if(en.includes(k))en=en.replaceAll(k,map[k])
   original.set(n,{zh,en});n.data=en
 }
}
function update(){
 document.documentElement.lang=english?'en':'zh-CN'
 button.textContent=english?'中文':'English'
 button.style.color='#173247'
 $('ips').placeholder=english?map[placeholder]:placeholder
 translate()
}
button.onclick=()=>{english=!english;localStorage.setItem('jSnakeLanguage',english?'en':'zh');update()}
update()
const render=paint
paint=()=>{render();if(english)translate()}
new MutationObserver(()=>{if(english&&/[\u4e00-\u9fff]/.test($('status').textContent))translate()}).observe($('status'),{childList:true})
})()
