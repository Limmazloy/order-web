#!/usr/bin/env python3
# order_web.py — сайт заявок «Сергей» + снег на фоне
# pip install fastapi uvicorn python-multipart requests

import os
import json
import shutil
from datetime import datetime
from typing import List

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import requests

app = FastAPI(title="Сергей — приём заявок")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
ORDERS_FILE = os.path.join(BASE_DIR, "orders.json")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

TG_TOKEN = os.getenv("TG_TOKEN", "")
TG_CHAT_ID = os.getenv("TG_CHAT_ID", "")
ADMIN_CODE = os.getenv("ADMIN_CODE", "sergey-admin")

def load_orders() -> List[dict]:
    if not os.path.exists(ORDERS_FILE):
        return []
    try:
        with open(ORDERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_orders(orders: List[dict]):
    with open(ORDERS_FILE, "w", encoding="utf-8") as f:
        json.dump(orders, f, ensure_ascii=False, indent=2)

def save_image(file: UploadFile) -> str:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "Нужна картинка")
    ext = os.path.splitext(file.filename or "")[1].lower() or ".jpg"
    if ext not in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        ext = ".jpg"
    name = f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}{ext}"
    path = os.path.join(UPLOAD_DIR, name)
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return f"/uploads/{name}"

def send_tg(text: str):
    if not TG_TOKEN or not TG_CHAT_ID:
        return False, "TG не настроен"
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
            json={"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "HTML"},
            timeout=10,
        )
        return (r.status_code == 200), f"TG {r.status_code}"
    except Exception as e:
        return False, f"TG ошибка: {e}"

@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML

@app.get("/api/orders")
async def get_orders():
    return load_orders()

@app.post("/api/order")
async def create_order(
    work_type: str = Form(...),
    area: int = Form(0),
    name: str = Form(...),
    phone: str = Form(...),
    task: str = Form(...),
    when: str = Form(...),
    budget: str = Form(...),
    photos: List[UploadFile] = File(default=[]),
):
    if work_type.lower() not in ("квартира", "дом"):
        raise HTTPException(400, "Тип работы: Квартира или Дом")
    for v in (name, phone, task, when, budget):
        if not v.strip():
            raise HTTPException(400, "Заполни все поля")

    photo_urls = []
    for f in photos[:3]:
        if f and f.filename:
            photo_urls.append(save_image(f))

    orders = load_orders()
    oid = f"ORD-{datetime.now().strftime('%y%m%d')}-{len(orders)+1:03d}"
    data = {
        "id": oid,
        "work_type": work_type.strip(),
        "area": int(area or 0),
        "name": name.strip(),
        "phone": phone.strip(),
        "task": task.strip(),
        "when": when.strip(),
        "budget": budget.strip(),
        "photos": photo_urls,
        "status": "новая",
        "created": datetime.now().isoformat(timespec="seconds"),
    }
    orders.insert(0, data)
    save_orders(orders)

    summary = (
        f"<b>🧾 Новая заявка №{data['id']}</b>\n"
        f"🏠 Тип: {data['work_type']}\n"
        f"📐 Площадь: {data['area'] or '—'}\n"
        f"🙍 Имя: {data['name']}\n"
        f"📞 Телефон: {data['phone']}\n"
        f"🛠 Что делать: {data['task']}\n"
        f"⏰ Когда: {data['when']}\n"
        f"💰 Бюджет: {data['budget']}\n"
        f"📸 Фото: {len(photo_urls)}\n"
        f"🕒 {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    )
    ok, msg = send_tg(summary)
    return {"id": oid, "summary": summary, "telegram": {"ok": ok, "msg": msg}, "photos": photo_urls}

@app.get("/admin", response_class=HTMLResponse)
async def admin_page():
    return ADMIN_HTML

@app.get("/api/admin/orders")
async def admin_orders(code: str):
    if code != ADMIN_CODE:
        raise HTTPException(403, "Только админ")
    return load_orders()

@app.post("/api/admin/status/{order_id}")
async def set_status(order_id: str, code: str = Form(...), status: str = Form(...)):
    if code != ADMIN_CODE:
        raise HTTPException(403, "Только админ")
    orders = load_orders()
    for o in orders:
        if o["id"] == order_id:
            o["status"] = status
            save_orders(orders)
            return {"ok": True}
    raise HTTPException(404, "не найдено")

HTML = r"""
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Сергей — заявка на работы</title>
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Playfair+Display:wght@600;700&display=swap" rel="stylesheet">
<style>
  :root{
    --bg:#0b0c0f; --panel:#111318; --line:#222631; --line2:#2e3340;
    --text:#eef1f7; --muted:#9299a9; --dim:#5b6272;
    --gold:#e2be74; --gold2:#ffe1a1;
    --ok:#2ecc71;
  }
  *{box-sizing:border-box}
  html,body{margin:0;min-height:100%}
  body{
    background:
      radial-gradient(900px 520px at 12% -10%, rgba(226,190,116,.18), transparent 60%),
      radial-gradient(800px 500px at 110% 8%, rgba(255,225,161,.10), transparent 55%),
      radial-gradient(700px 420px at 50% 115%, rgba(226,190,116,.08), transparent 60%),
      linear-gradient(180deg,#0b0c0f,#07080a);
    color:var(--text); font-family:Manrope,system-ui,sans-serif;
  }
  #snow{
    position:fixed; inset:0; width:100%; height:100%;
    pointer-events:none; z-index:1;
  }
  .wrap{max-width:920px; margin:0 auto; padding:28px 20px 70px; position:relative; z-index:2;}
  .top{display:flex; align-items:center; justify-content:space-between; gap:16px; margin-bottom:22px;}
  .brand{display:flex; align-items:center; gap:14px;}
  .logo{
    width:48px;height:48px;border-radius:14px;display:grid;place-items:center;
    background:linear-gradient(135deg,var(--gold),#b78f4a); color:#151006;
    font-family:"Playfair Display",serif; font-weight:700; font-size:22px;
    box-shadow:0 10px 34px rgba(226,190,116,.42);
  }
  .brand h1{margin:0; font-size:18px; letter-spacing:.2px;}
  .brand p{margin:2px 0 0; color:var(--muted); font-size:12.5px;}
  .badge{
    display:flex; align-items:center; gap:8px; font-size:12px; color:var(--muted);
    border:1px solid var(--line); background:rgba(255,255,255,.02); padding:8px 12px; border-radius:999px;
  }
  .dot{width:7px;height:7px;border-radius:50%; background:var(--ok); box-shadow:0 0 10px var(--ok);}
  .card{
    background:linear-gradient(180deg,rgba(255,255,255,.035),rgba(255,255,255,.01)), var(--panel);
    border:1px solid rgba(226,190,116,.18); border-radius:20px;
    box-shadow:0 24px 70px rgba(0,0,0,.55), 0 0 0 1px rgba(226,190,116,.05) inset; overflow:hidden;
  }
  .progress{padding:18px 22px 0;}
  .steps{display:flex; gap:8px;}
  .pill{flex:1; height:5px; border-radius:99px; background:#1a1d25; overflow:hidden;}
  .pill i{display:block; height:100%; width:0; background:linear-gradient(90deg,var(--gold),var(--gold2)); transition:width .4s;}
  .pmeta{display:flex; justify-content:space-between; margin-top:9px; font-size:11.5px; color:var(--dim); font-family:ui-monospace,Menlo,monospace;}
  .chat{padding:16px 22px 4px; display:flex; flex-direction:column; gap:9px; max-height:220px; overflow-y:auto;}
  .msg{display:flex; gap:10px; animation:in .3s both;}
  .msg.user{flex-direction:row-reverse;}
  .av{width:32px;height:32px;border-radius:10px;flex:0 0 32px;display:grid;place-items:center;font-weight:700;font-size:12.5px;background:#1b1f28;border:1px solid var(--line2);}
  .msg.bot .av{background:linear-gradient(135deg,var(--gold),#b78f4a); color:#151006; border:none; font-family:"Playfair Display",serif;}
  .bubble{background:#12151c; border:1px solid var(--line); padding:10px 13px; border-radius:13px; max-width:78%; font-size:14px; line-height:1.5;}
  .msg.user .bubble{background:rgba(226,190,116,.12); border-color:rgba(226,190,116,.4);}
  @keyframes in{from{opacity:0; transform:translateY(6px)} to{opacity:1; transform:none}}
  .panel{padding:14px 22px 26px;}
  .stage{display:none; animation:in .3s both;}
  .stage.active{display:block;}
  .label{font-size:11.5px; letter-spacing:.14em; text-transform:uppercase; color:var(--gold); margin:0 0 8px; font-family:ui-monospace,Menlo,monospace;}
  .title{font-family:"Playfair Display",serif; font-size:26px; margin:0 0 14px; font-weight:600;}
  .choices{display:grid; grid-template-columns:1fr 1fr; gap:12px;}
  .choice{
    text-align:left; background:#12151c; border:1px solid var(--line); border-radius:16px; padding:18px;
    color:var(--text); cursor:pointer; transition:.2s; font-family:inherit;
    display:flex; gap:14px; align-items:center;
  }
  .choice:hover{border-color:var(--gold); transform:translateY(-2px); box-shadow:0 14px 34px rgba(226,190,116,.18);}
  .choice .ico{font-size:26px;}
  .choice b{display:block; font-size:15px;}
  .choice span{font-size:12.5px; color:var(--muted);}
  .grid{display:grid; gap:12px;}
  @media(min-width:640px){ .grid.two{grid-template-columns:1fr 1fr;} }
  .field{display:flex; flex-direction:column; gap:7px;}
  .field label{font-size:12.5px; color:var(--muted);}
  input[type=text], input[type=tel], input[type=number], textarea, select{
    width:100%; background:#0e1117; border:1px solid var(--line); color:var(--text);
    border-radius:12px; padding:13px 14px; font:inherit; outline:none; transition:.2s;
  }
  input:focus, textarea:focus, select:focus{border-color:var(--gold); box-shadow:0 0 0 3px rgba(226,190,116,.16);}
  textarea{min-height:88px; resize:vertical;}
  input[type=file]{color:var(--muted);}
  .hint{font-size:12px; color:var(--dim);}
  .btn{border:none; border-radius:12px; padding:14px 18px; font:inherit; font-weight:700; font-size:15px; cursor:pointer; transition:.2s;}
  .btn.primary{background:linear-gradient(135deg,var(--gold),var(--gold2)); color:#151006; width:100%; box-shadow:0 10px 28px rgba(226,190,116,.25);}
  .btn.primary:hover{filter:brightness(1.06); transform:translateY(-1px);}
  .btn.ghost{background:#12151c; border:1px solid var(--line); color:var(--text);}
  .btn.ghost:hover{border-color:var(--gold); color:var(--gold2);}
  .row{display:flex; gap:10px; margin-top:16px; flex-wrap:wrap;}
  .row .btn{flex:1; justify-content:center;}
  .summary{background:#0e1117; border:1px solid var(--line); border-radius:14px; padding:16px; font-family:ui-monospace,Menlo,monospace; font-size:13px; line-height:1.8; white-space:pre-wrap;}
  .summary b{color:var(--gold2);}
  .err{color:#ff6b74; font-size:12.5px; min-height:16px;}
  .calc{margin-top:10px; font-size:13px; color:var(--muted); background:#0e1117; border:1px dashed var(--line2); padding:10px 12px; border-radius:10px;}
  .calc b{color:var(--gold2);}
  .success{text-align:center; padding:8px 0 2px;}
  .ring{width:72px;height:72px;border-radius:50%;margin:0 auto 14px;display:grid;place-items:center;background:rgba(46,204,113,.12);border:1px solid rgba(46,204,113,.4);font-size:32px;color:var(--ok);}
  .success h2{font-family:"Playfair Display",serif; margin:0 0 6px; font-size:24px;}
  .success p{margin:0; color:var(--muted); font-size:14px;}
  .oid{font-family:ui-monospace,monospace; color:var(--gold2); font-weight:700;}
  .hidden{display:none!important;}
  footer{margin-top:40px; text-align:center; color:var(--dim); font-size:12px;}
</style>
</head>
<body>
<canvas id="snow"></canvas>

<div class="wrap">
  <div class="top">
    <div class="brand">
      <div class="logo">С</div>
      <div>
        <h1>Сергей</h1>
        <p>Приём заявок на ремонт и отделку</p>
      </div>
    </div>
    <div class="badge"><span class="dot"></span> на связи</div>
  </div>

  <div class="card">
    <div class="progress">
      <div class="steps">
        <div class="pill"><i id="p1"></i></div>
        <div class="pill"><i id="p2"></i></div>
        <div class="pill"><i id="p3"></i></div>
        <div class="pill"><i id="p4"></i></div>
        <div class="pill"><i id="p5"></i></div>
        <div class="pill"><i id="p6"></i></div>
      </div>
      <div class="pmeta"><span id="step-name">Шаг 1 из 6</span><span id="step-pct">0%</span></div>
    </div>

    <div class="chat" id="chat"></div>

    <div class="panel">
      <div class="stage active" id="s1">
        <p class="label">Тип объекта</p>
        <h2 class="title">Что будем делать?</h2>
        <div class="choices">
          <button class="choice" onclick="pickType('Квартира')">
            <span class="ico">🏢</span>
            <span><b>Квартира</b><span>ремонт, отделка, сантехника</span></span>
          </button>
          <button class="choice" onclick="pickType('Дом')">
            <span class="ico">🏠</span>
            <span><b>Дом</b><span>фасад, кровля, коммуникации</span></span>
          </button>
        </div>
      </div>

      <div class="stage" id="s2">
        <p class="label">Контакты</p>
        <h2 class="title">Как к вам обращаться?</h2>
        <div class="field">
          <label>Имя</label>
          <input id="name" type="text" placeholder="Например, Алексей">
          <div class="err" id="err-name"></div>
        </div>
        <div class="row"><button class="btn primary" onclick="stepName()">Далее →</button></div>
      </div>

      <div class="stage" id="s3">
        <p class="label">Связь</p>
        <h2 class="title">Номер телефона</h2>
        <div class="field">
          <label>Телефон</label>
          <input id="phone" type="tel" placeholder="+7 900 000-00-00">
          <div class="err" id="err-phone"></div>
        </div>
        <div class="row">
          <button class="btn ghost" onclick="go(2)">← Назад</button>
          <button class="btn primary" onclick="stepPhone()">Далее →</button>
        </div>
      </div>

      <div class="stage" id="s4">
        <p class="label">Объём</p>
        <h2 class="title">Что нужно сделать?</h2>
        <div class="grid two">
          <div class="field">
            <label>Площадь, м²</label>
            <input id="area" type="number" min="0" placeholder="Например, 45">
          </div>
          <div class="field">
            <label>Сроки</label>
            <input id="when" type="text" placeholder="Например, в течение месяца">
          </div>
        </div>
        <div class="field">
          <label>Задача</label>
          <textarea id="task" placeholder="Опишите объём работ: что, где, материалы, пожелания"></textarea>
          <div class="err" id="err-task"></div>
        </div>
        <div class="field">
          <label>Фото (до 3) — необязательно</label>
          <input id="photos" type="file" accept="image/*" multiple>
          <div class="hint">Помогает точнее оценить работу</div>
        </div>
        <div class="row">
          <button class="btn ghost" onclick="go(3)">← Назад</button>
          <button class="btn primary" onclick="stepTask()">Далее →</button>
        </div>
      </div>

      <div class="stage" id="s5">
        <p class="label">Бюджет</p>
        <h2 class="title">Сколько готовы отдать?</h2>
        <div class="field">
          <label>Бюджет</label>
          <input id="budget" type="text" placeholder="Например, 150 000 ₽">
          <div class="calc" id="calc"></div>
          <div class="err" id="err-budget"></div>
        </div>
        <div class="row">
          <button class="btn ghost" onclick="go(4)">← Назад</button>
          <button class="btn primary" onclick="stepBudget()">Показать сводку →</button>
        </div>
      </div>

      <div class="stage" id="s6">
        <p class="label">Проверка</p>
        <h2 class="title">Всё верно?</h2>
        <div class="summary" id="summary"></div>
        <div class="row">
          <button class="btn ghost" onclick="go(5)">✏️ Исправить</button>
          <button class="btn primary" onclick="confirmOrder()">✅ Подтвердить</button>
        </div>
        <div class="err" id="err-final"></div>
      </div>

      <div class="stage" id="s7">
        <div class="success">
          <div class="ring">✓</div>
          <h2>Заявка принята</h2>
          <p>Номер: <span class="oid" id="oid">—</span></p>
          <p style="margin-top:8px">Сергей ответит вам в личные сообщения.</p>
        </div>
        <div class="row"><button class="btn ghost" onclick="resetAll()">Оформить ещё одну</button></div>
      </div>
    </div>
  </div>
  <footer>Сергей · приём заявок · конфиденциально</footer>
</div>

<script>
/* снег */
(function(){
  const canvas=document.getElementById('snow'),ctx=canvas.getContext('2d');
  let w=canvas.width=window.innerWidth,h=canvas.height=window.innerHeight,flakes=[];
  window.addEventListener('resize',()=>{w=canvas.width=window.innerWidth;h=canvas.height=window.innerHeight});
  for(let i=0;i<90;i++){
    flakes.push({
      x:Math.random()*w, y:Math.random()*h,
      r:Math.random()*2.4+0.8,
      s:Math.random()*0.8+0.35,
      d:Math.random()*0.8-0.4,
      o:Math.random()*0.5+0.25
    });
  }
  function draw(){
    ctx.clearRect(0,0,w,h);
    for(const f of flakes){
      ctx.beginPath();
      ctx.arc(f.x,f.y,f.r,0,Math.PI*2);
      ctx.fillStyle='rgba(255,236,196,'+f.o+')';
      ctx.fill();
      f.y+=f.s; f.x+=f.d;
      if(f.y>h+5){f.y=-5; f.x=Math.random()*w}
      if(f.x>w+5)f.x=-5;
      if(f.x<-5)f.x=w+5;
    }
    requestAnimationFrame(draw);
  }
  draw();
})();

const state = { step:1, type:null, data:{}, photos:[] };

function addMsg(who, text){
  const chat = document.getElementById('chat');
  const wrap = document.createElement('div');
  wrap.className = 'msg ' + who;
  const av = document.createElement('div');
  av.className = 'av';
  av.textContent = who === 'bot' ? 'С' : 'Вы';
  const b = document.createElement('div');
  b.className = 'bubble';
  b.textContent = text;
  wrap.appendChild(av); wrap.appendChild(b);
  chat.appendChild(wrap);
  chat.scrollTop = chat.scrollHeight;
}

function setProgress(n){
  state.step = n;
  const pct = Math.round((n-1)/6*100);
  for(let i=1;i<=6;i++){
    const el = document.getElementById('p'+i);
    if(el) el.style.width = i < n ? '100%' : (i===n ? '55%' : '0%');
  }
  document.getElementById('step-name').textContent = n<=6 ? `Шаг ${n} из 6` : 'Готово';
  document.getElementById('step-pct').textContent = n>6 ? '100%' : pct + '%';
}

function show(id){
  document.querySelectorAll('.stage').forEach(s=>s.classList.remove('active'));
  document.getElementById(id).classList.add('active');
}

function go(n){
  if(n<=6) setProgress(n);
  show('s'+n);
  if(n===6) renderSummary();
}

function err(id, msg){ document.getElementById(id).textContent = msg || ''; }

function pickType(t){
  state.type = t;
  addMsg('user', t);
  addMsg('bot', 'Отлично. Как к вам обращаться?');
  go(2);
}

function stepName(){
  const v = document.getElementById('name').value.trim();
  if(v.length < 2){ err('err-name','Введите имя (минимум 2 символа)'); return; }
  err('err-name','');
  state.data.name = v;
  addMsg('user', v);
  addMsg('bot', 'Оставьте номер телефона для связи.');
  go(3);
}

function stepPhone(){
  const v = document.getElementById('phone').value.trim();
  if(!/^\+?[\d\s\-()]{7,}$/.test(v)){ err('err-phone','Введите корректный номер'); return; }
  err('err-phone','');
  state.data.phone = v;
  addMsg('user', v);
  addMsg('bot', 'Опишите, что нужно сделать, и при желании приложите фото.');
  go(4);
}

function stepTask(){
  const task = document.getElementById('task').value.trim();
  const when = document.getElementById('when').value.trim();
  const area = document.getElementById('area').value.trim();
  if(task.length < 5){ err('err-task','Опишите задачу подробнее'); return; }
  if(!when){ err('err-task','Укажите сроки'); return; }
  err('err-task','');
  state.data.task = task;
  state.data.when = when;
  state.data.area = area ? parseInt(area) : 0;

  const files = document.getElementById('photos').files;
  state.photos = Array.from(files).slice(0,3);

  addMsg('user', task);
  addMsg('bot', 'Ориентир по стоимости посчитаю ниже. Какой бюджет?');
  const base = state.type === 'Дом' ? 2500 : 1800;
  const calc = state.data.area ? state.data.area * base : base * 10;
  document.getElementById('calc').innerHTML = state.data.area
    ? `Ориентир: <b>${calc.toLocaleString('ru-RU')} ₽</b> (${base} ₽/м² × ${state.data.area} м²)`
    : `Ориентир: <b>${base.toLocaleString('ru-RU')} ₽/м²</b>`;
  go(5);
}

function stepBudget(){
  const b = document.getElementById('budget').value.trim();
  if(!b){ err('err-budget','Укажите бюджет'); return; }
  err('err-budget','');
  state.data.budget = b;
  addMsg('user', b);
  addMsg('bot', 'Проверьте сводку — всё верно?');
  go(6);
}

function renderSummary(){
  const s =
`Тип работы: ${state.type}
Имя: ${state.data.name}
Телефон: ${state.data.phone}
Площадь: ${state.data.area || '—'} м²
Что делать: ${state.data.task}
Когда: ${state.data.when}
Бюджет: ${state.data.budget}
Фото: ${state.photos.length}`;
  document.getElementById('summary').textContent = s;
}

async function confirmOrder(){
  err('err-final','');
  const fd = new FormData();
  fd.append('work_type', state.type);
  fd.append('area', state.data.area || 0);
  fd.append('name', state.data.name);
  fd.append('phone', state.data.phone);
  fd.append('task', state.data.task);
  fd.append('when', state.data.when);
  fd.append('budget', state.data.budget);
  state.photos.forEach(f => fd.append('photos', f));
  try{
    const r = await fetch('/api/order', {method:'POST', body: fd});
    const data = await r.json();
    if(!r.ok){ err('err-final', data.detail || ('Ошибка ' + r.status)); return; }
    document.getElementById('oid').textContent = data.id;
    setProgress(7);
    show('s7');
    addMsg('bot', 'Заявка №' + data.id + ' принята. Сергей ответит в личные сообщения.');
  }catch(e){
    err('err-final', 'Ошибка соединения: ' + e);
  }
}

function resetAll(){
  state.step = 1; state.type = null; state.data = {}; state.photos = [];
  ['name','phone','task','when','budget','area'].forEach(id=>document.getElementById(id).value='');
  document.getElementById('photos').value = '';
  document.getElementById('chat').innerHTML = '';
  addMsg('bot', 'Здравствуйте! Меня зовут Сергей. Я помогу оформить заявку.');
  addMsg('bot', 'Выберите тип работы: квартира или дом.');
  setProgress(1);
  show('s1');
}

addMsg('bot', 'Здравствуйте! Меня зовут Сергей. Я помогу оформить заявку.');
addMsg('bot', 'Выберите тип работы: квартира или дом.');
setProgress(1);
</script>
</body>
</html>
"""

ADMIN_HTML = r"""
<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><title>Заявки</title>
<style>
body{background:#0b0c0f;color:#eef1f7;font-family:system-ui;padding:24px}
input,button{padding:10px 12px;border-radius:10px;border:1px solid #2e3340;background:#12151c;color:#eef1f7}
.card{background:#111318;border:1px solid #222631;border-radius:14px;padding:14px;margin:10px 0}
</style></head><body>
<h2>Заявки</h2>
<input id="code" placeholder="Код админа"><button onclick="load()">Показать</button>
<div id="list"></div>
<script>
async function load(){
  const code=document.getElementById('code').value;
  const r=await fetch('/api/admin/orders?code='+encodeURIComponent(code));
  if(!r.ok){ document.getElementById('list').innerHTML='Неверный код'; return; }
  const items=await r.json();
  document.getElementById('list').innerHTML = items.map(o=>`<div class="card">
    <b>${o.id}</b> · ${o.work_type} · ${o.name} · ${o.phone} · ${o.status}<br>
    ${o.task}<br>Когда: ${o.when} · Бюджет: ${o.budget} · Площадь: ${o.area||'—'}<br>
    Фото: ${(o.photos||[]).join(', ')||'—'}
  </div>`).join('') || 'Нет заявок';
}
</script></body></html>
"""

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))