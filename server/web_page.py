"""HTML of the dashboard (rendered by the "/" route)."""

PAGE = """<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ESP32-CAM Security</title>
<style>
  body{margin:0;padding:20px;font-family:Arial,sans-serif;background:#111827;color:#f9fafb}
  .wrap{max-width:900px;margin:auto}
  .view{overflow:hidden;background:#000;border-radius:8px}
  img.live{display:block;width:100%;transition:transform .1s}
  .card{background:#1f2937;border-radius:10px;padding:16px;margin-top:16px}
  .ok{color:#4ade80}.bad{color:#f87171}.warn{color:#fbbf24}
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:10px}
  .grid img{width:100%;border-radius:6px}.grid small{color:#9ca3af}
  button{background:#2563eb;color:#fff;border:0;border-radius:6px;padding:8px 14px;font-size:15px;cursor:pointer}
  button:disabled{opacity:.5}
  .set{display:grid;grid-template-columns:150px 1fr 60px;align-items:center;gap:10px;margin:12px 0}
  .set input[type=range],.set select{width:100%}
  .set output{text-align:right;color:#9ca3af}
  .hint{color:#9ca3af;font-size:13px;margin:4px 0 0}
  @media (max-width:520px){.set{grid-template-columns:110px 1fr 50px}}
</style></head><body><div class="wrap">
<h2>ESP32-CAM Security</h2>
<div class="view" id="view"><img class="live" id="live" alt="Live stream"></div>
<div class="card">
  <div id="status">Đang tải trạng thái...</div>
  <p><button id="snap" onclick="snap()">📸 Chụp ngay</button>
     <span id="snapmsg"></span></p>
</div>
<div class="card"><b>Cài đặt</b>
  <div class="set"><label for="zoom">Zoom</label>
    <input type="range" id="zoom" min="1" max="4" step="0.1" value="1">
    <output id="zoomv">1.0×</output></div>
  <p class="hint">Zoom chỉ phóng to phần hiển thị trên trang này (rê chuột để chọn vùng); ảnh lưu và ảnh gửi đi vẫn là khung gốc.</p>
  <div class="set"><label for="bri">Độ sáng</label>
    <input type="range" id="bri" min="-2" max="2" step="1" value="0" class="cam">
    <output id="briv">0</output></div>
  <div class="set"><label for="con">Tương phản</label>
    <input type="range" id="con" min="-2" max="2" step="1" value="0" class="cam">
    <output id="conv">0</output></div>
  <div class="set"><label for="res">Độ phân giải</label>
    <select id="res" class="cam">
      <option value="qvga">QVGA 320×240</option>
      <option value="vga">VGA 640×480</option>
      <option value="svga">SVGA 800×600</option>
    </select><span></span></div>
  <div class="set"><label for="sens">Độ nhạy chuyển động</label>
    <input type="range" id="sens" min="1" max="10" step="1" value="5">
    <output id="sensv">5</output></div>
  <p class="hint">Độ nhạy cao: báo cả chuyển động nhỏ (dễ báo nhầm). Độ nhạy thấp: chỉ báo chuyển động lớn.</p>
  <div id="setmsg" class="hint"></div>
</div>
<div class="card"><b>Sự kiện chuyển động gần đây</b>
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

/* ---------- zoom (display only) ---------- */
function setZoom(z){
  live.style.transform='scale('+z+')';
  $('zoomv').textContent=Number(z).toFixed(1)+'×';
  view.style.cursor=z>1?'crosshair':'';
  try{localStorage.setItem('zoom',z);}catch(e){}
}
$('zoom').oninput=e=>setZoom(e.target.value);
view.onmousemove=e=>{  // the zoomed area follows the mouse
  const r=view.getBoundingClientRect();
  live.style.transformOrigin=((e.clientX-r.left)/r.width*100)+'% '+((e.clientY-r.top)/r.height*100)+'%';
};
try{
  const z=localStorage.getItem('zoom');
  if(z){$('zoom').value=z;setZoom(z);}
}catch(e){}

/* ---------- camera + motion settings ---------- */
const RES_ORDER=['qvga','vga','svga'];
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
