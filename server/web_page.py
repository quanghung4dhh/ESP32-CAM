"""HTML of the dashboard (rendered by the "/" route)."""

PAGE = """<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ESP32-CAM Security</title>
<style>
  *{box-sizing:border-box}
  body{margin:0;padding:12px 16px;font-family:Arial,sans-serif;background:#111827;color:#f9fafb}
  h2{margin:0 0 10px;font-size:20px}
  /* stream on the left, controls on the right */
  .main{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:16px;align-items:start}
  .view{position:relative;overflow:hidden;background:#000;border-radius:8px;
        height:calc(100vh - 70px);min-height:240px;cursor:grab;touch-action:none;user-select:none}
  .view.drag{cursor:grabbing}
  img.live{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;
           transform-origin:center center;pointer-events:none;-webkit-user-drag:none}
  .badge{position:absolute;left:8px;bottom:8px;background:rgba(0,0,0,.6);padding:3px 8px;
         border-radius:6px;font-size:12px;pointer-events:none}
  .side{max-height:calc(100vh - 70px);overflow-y:auto}
  .card{background:#1f2937;border-radius:10px;padding:14px;margin-bottom:14px}
  .ok{color:#4ade80}.bad{color:#f87171}.warn{color:#fbbf24}
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:10px}
  .grid img{width:100%;border-radius:6px}.grid small{color:#9ca3af}
  button{background:#2563eb;color:#fff;border:0;border-radius:6px;padding:8px 14px;font-size:15px;cursor:pointer}
  button.sec{background:#374151;padding:5px 10px;font-size:13px}
  button:disabled{opacity:.5}
  .set{display:grid;grid-template-columns:105px 1fr 34px;align-items:center;gap:8px;margin:10px 0}
  .set input[type=range],.set select{width:100%}
  .set output{text-align:right;color:#9ca3af}
  .hint{color:#9ca3af;font-size:12px;margin:4px 0 0;line-height:1.4}
  .events{margin-top:4px}
  @media (max-width:900px){
    .main{grid-template-columns:1fr}
    .view{height:55vh}
    .side{max-height:none;overflow:visible}
  }
</style></head><body><div class="wrap">
<h2>ESP32-CAM Security</h2>
<div class="main">
<div class="view" id="view"><img class="live" id="live" alt="Live stream">
  <div class="badge" id="badge">1.0×</div></div>
<div class="side">
<div class="card">
  <div id="status">Đang tải trạng thái...</div>
  <p><button id="snap" onclick="snap()">📸 Chụp ngay</button>
     <span id="snapmsg"></span></p>
</div>
<div class="card"><b>Cài đặt</b>
  <div class="set"><label for="zoom">Zoom</label>
    <input type="range" id="zoom" min="1" max="4" step="0.1" value="1">
    <output id="zoomv">1.0×</output></div>
  <p class="hint">Lăn chuột để zoom, kéo thả ảnh để di chuyển, nhấp đúp để về ban đầu. Zoom chỉ phóng to phần hiển thị trên trang này; ảnh lưu và ảnh gửi đi vẫn là khung gốc.
    <button class="sec" type="button" onclick="resetView()">Đặt lại zoom</button></p>
  <div class="set"><label for="bri">Độ sáng</label>
    <input type="range" id="bri" min="-3" max="3" step="1" value="0" class="cam">
    <output id="briv">0</output></div>
  <div class="set"><label for="con">Tương phản</label>
    <input type="range" id="con" min="-3" max="3" step="1" value="0" class="cam">
    <output id="conv">0</output></div>
  <div class="set"><label for="res">Độ phân giải</label>
    <select id="res" class="cam">
      <option value="qvga">QVGA 320×240</option>
      <option value="cif">CIF 352×288</option>
      <option value="vga">VGA 640×480</option>
      <option value="svga">SVGA 800×600</option>
      <option value="xga">XGA 1024×768</option>
      <option value="hd">HD 1280×720</option>
      <option value="sxga">SXGA 1280×1024</option>
      <option value="uxga">UXGA 1600×1200</option>
    </select><span></span></div>
  <p class="hint">Độ phân giải cao: ảnh nét hơn nhưng fps thấp hơn và cần nguồn 5V ổn định.</p>
  <div class="set"><label for="sens">Độ nhạy chuyển động</label>
    <input type="range" id="sens" min="1" max="10" step="1" value="5">
    <output id="sensv">5</output></div>
  <p class="hint">Độ nhạy cao: báo cả chuyển động nhỏ (dễ báo nhầm). Độ nhạy thấp: chỉ báo chuyển động lớn.</p>
  <div id="setmsg" class="hint"></div>
</div>
</div>
</div>
<div class="card events"><b>Sự kiện chuyển động gần đây</b>
  <div class="grid" id="events"></div></div>
<script>
const $=id=>document.getElementById(id);
const live=$('live'),view=$('view');

/* ---------- live stream ---------- */
function startStream(){live.src='/stream?'+Date.now();}
live.onerror=()=>setTimeout(startStream,3000);
startStream();

/* ---------- snapshot ---------- */
async function snap(){
  const b=$('snap'),m=$('snapmsg');
  b.disabled=true;
  try{
    const r=await fetch('/api/snapshot',{method:'POST'});
    const j=await r.json();
    m.textContent=r.ok?'Đã lưu '+j.file:(j.error||'Lỗi');
  }catch(e){m.textContent='Lỗi kết nối';}
  b.disabled=false;
  refresh();
}

/* ---------- zoom + pan (display only) ---------- */
let zoom=1,panX=0,panY=0;
function clampPan(){
  const W=view.clientWidth,H=view.clientHeight;
  const nw=live.naturalWidth||W,nh=live.naturalHeight||H;
  const k=Math.min(W/nw,H/nh);            // object-fit: contain
  const mx=Math.max(0,(nw*k*zoom-W)/2),my=Math.max(0,(nh*k*zoom-H)/2);
  panX=Math.min(mx,Math.max(-mx,panX));
  panY=Math.min(my,Math.max(-my,panY));
}
function applyView(){
  clampPan();
  live.style.transform='translate('+panX+'px,'+panY+'px) scale('+zoom+')';
  $('zoomv').textContent=zoom.toFixed(1)+'×';
  $('zoom').value=zoom;
  $('badge').textContent=zoom.toFixed(1)+'×'+(live.naturalWidth?'  '+live.naturalWidth+'×'+live.naturalHeight:'');
  try{localStorage.setItem('zoom',zoom);}catch(e){}
}
function zoomAt(z,cx,cy){  // keep the point under (cx,cy) fixed
  z=Math.min(4,Math.max(1,z));
  const r=view.getBoundingClientRect();
  const dx=cx-(r.left+r.width/2),dy=cy-(r.top+r.height/2),k=z/zoom;
  panX=dx-(dx-panX)*k;panY=dy-(dy-panY)*k;zoom=z;applyView();
}
function resetView(){panX=panY=0;zoom=1;applyView();}
$('zoom').oninput=e=>{
  const r=view.getBoundingClientRect();
  zoomAt(Number(e.target.value),r.left+r.width/2,r.top+r.height/2);
};
view.addEventListener('wheel',e=>{
  e.preventDefault();
  zoomAt(zoom*(e.deltaY<0?1.15:1/1.15),e.clientX,e.clientY);
},{passive:false});
view.ondblclick=resetView;
let drag=null;
view.onpointerdown=e=>{
  if(e.button!==0)return;
  drag={x:e.clientX,y:e.clientY,px:panX,py:panY};
  view.setPointerCapture(e.pointerId);view.classList.add('drag');
};
view.onpointermove=e=>{
  if(!drag)return;
  panX=drag.px+e.clientX-drag.x;panY=drag.py+e.clientY-drag.y;applyView();
};
view.onpointerup=view.onpointercancel=()=>{drag=null;view.classList.remove('drag');};
window.addEventListener('resize',applyView);
live.onload=applyView;
setInterval(()=>{if(zoom>1)applyView();},1000);  // picture size may change
try{
  const z=parseFloat(localStorage.getItem('zoom'));
  if(z>=1&&z<=4)zoom=z;
}catch(e){}
applyView();

/* ---------- camera + motion settings ---------- */
const RES_ORDER=['qvga','cif','vga','svga','xga','hd','sxga','uxga'];
function msg(text,bad){const m=$('setmsg');m.textContent=text;m.style.color=bad?'#f87171':'';}

async function loadSettings(){
  try{
    const s=await (await fetch('/api/settings')).json();
    $('sens').value=s.sensitivity;$('sensv').textContent=s.sensitivity;
    document.querySelectorAll('.cam').forEach(el=>el.disabled=!s.camera_reachable);
    if(!s.camera_reachable){msg('Không kết nối được camera: các cài đặt camera tạm bị khóa.',true);return;}
    msg('');
    $('bri').value=s.brightness;$('briv').textContent=s.brightness;
    $('con').value=s.contrast;$('conv').textContent=s.contrast;
    const max=RES_ORDER.indexOf(s.max_resolution);
    for(const o of $('res').options)o.disabled=RES_ORDER.indexOf(o.value)>max;
    if(RES_ORDER.includes(s.resolution))$('res').value=s.resolution;
  }catch(e){msg('Lỗi tải cài đặt',true);}
}

async function sendSetting(name,val){
  try{
    const r=await fetch('/api/settings/'+name+'?val='+encodeURIComponent(val),{method:'POST'});
    const j=await r.json();
    if(!r.ok){msg(j.error||'Lỗi',true);loadSettings();return;}
    msg('Đã áp dụng.');
  }catch(e){msg('Lỗi kết nối',true);}
}
[['bri','briv','brightness'],['con','conv','contrast'],['sens','sensv','sensitivity']].forEach(([id,out,name])=>{
  $(id).oninput=e=>{$(out).textContent=e.target.value;};
  $(id).onchange=e=>sendSetting(name,e.target.value);  // sent when the slider is released
});
$('res').onchange=async e=>{
  await sendSetting('resolution',e.target.value);
  setTimeout(startStream,500);  // reconnect so the new size shows up cleanly
};
loadSettings();

/* ---------- status + events ---------- */
async function refresh(){
  try{
    const s=await (await fetch('/status')).json();
    const cam=s.camera_online?'<span class="ok">camera online</span>':'<span class="bad">camera offline</span>';
    const mo=s.motion_now?'<span class="warn">đang có chuyển động</span>':'không có chuyển động';
    $('status').innerHTML=
      cam+' · '+mo+' · thông báo: '+s.notify+' · '+s.frames+' khung';
    $('events').innerHTML=s.events.map(e=>
      '<a href="/events/'+e.file+'" target="_blank"><img src="/events/'+e.file+
      '"><small>'+e.time+(e.kind==='manual'?' · chụp tay':'')+'</small></a>').join('')||'<small>Chưa có.</small>';
  }catch(e){}
}
refresh();setInterval(refresh,2000);
</script></div></body></html>"""
