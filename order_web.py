#!/usr/bin/env python3
# order_web.py — веб-сайт заявок (Сергей), улучшенный UI
# Python 3.10+
# pip install fastapi uvicorn requests

import os
import json
import requests
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="Сергей — приём заявок")
ORDERS_FILE = "orders.json"
TG_TOKEN = os.getenv("TG_TOKEN", "")
TG_ADMIN_GROUP = os.getenv("TG_ADMIN_GROUP", "")

def load_orders():
    if not os.path.exists(ORDERS_FILE):
        return []
    try:
        with open(ORDERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_orders(orders):
    with open(ORDERS_FILE, "w", encoding="utf-8") as f:
        json.dump(orders, f, ensure_ascii=False, indent=2)

def send_telegram(text):
    if not TG_TOKEN or not TG_ADMIN_GROUP:
        return False, "TG не настроен"
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
            json={"chat_id": TG_ADMIN_GROUP, "text": text},
            timeout=10,
        )
        return (r.status_code == 200), f"TG {r.status_code}"
    except Exception as e:
        return False, f"TG ошибка: {e}"

class OrderIn(BaseModel):
    work_type: str
    name: str
    phone: str
    task: str
    when: str
    budget: str

@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML_PAGE

@app.get("/api/orders")
async def get_orders():
    return load_orders()

@app.post("/api/order")
async def create_order(order: OrderIn):
    if order.work_type.lower() not in ("квартира", "дом"):
        raise HTTPException(400, "Тип работы: Квартира или Дом")
    for field in ("name", "phone", "task", "when", "budget"):
        if not getattr(order, field).strip():
            raise HTTPException(400, f"Поле {field} обязательно")

    orders = load_orders()
    oid = f"ORD-{datetime.now().strftime('%y%m%d')}-{len(orders)+1:03d}"
    data = {
        "id": oid,
        "work_type": order.work_type.strip(),
        "name": order.name.strip(),
        "phone": order.phone.strip(),
        "task": order.task.strip(),
        "when": order.when.strip(),
        "budget": order.budget.strip(),
        "created": datetime.now().isoformat(timespec="seconds"),
    }
    orders.append(data)
    save_orders(orders)

    summary = (
        f"🧾 Заявка №{data['id']}\n"
        f"🏠 Тип: {data['work_type']}\n"
        f"🙍 Имя: {data['name']}\n"
        f"📞 Телефон: {data['phone']}\n"
        f"🛠 Что делать: {data['task']}\n"
        f"⏰ Когда: {data['when']}\n"
        f"💰 Бюджет: {data['budget']}\n"
    )
    tg_ok, tg_msg = send_telegram(summary)
    return {"id": oid, "summary": summary, "telegram": {"ok": tg_ok, "msg": tg_msg}}

HTML_PAGE = r"""
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Сергей — приём заявок</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
  :root{
    --bg:#07080b; --bg2:#0c0e13; --card:#11141b; --card2:#151922;
    --border:#1e2430; --border2:#2a3242;
    --text:#eef1f6; --muted:#8c94a6; --dim:#5a6272;
    --accent:#ff4d5a; --accent2:#ff7a45; --ok:#28c76f;
    --shadow:0 18px 60px rgba(0,0,0,.55);
    --radius:16px;
  }
  *{box-sizing:border-box}
  html,body{height:100%}
  body{
    margin:0; color:var(--text); font-family:Inter,system-ui,sans-serif;
    background:
      radial-gradient(1200px 600px at 15% -10%, rgba(255,77,90,.13), transparent 60%),
      radial-gradient(900px 500px at 110% 10%, rgba(255,122,69,.08), transparent 55%),
      linear-gradient(180deg,var(--bg) 0%, var(--bg2) 100%);
    min-height:100vh; overflow-x:hidden;
  }
  body::before{
    content:""; position:fixed; inset:0; pointer-events:none; opacity:.35;
    background-image:radial-gradient(rgba(255,255,255,.05) 1px, transparent 1px);
    background-size:28px 28px; mask-image:radial-gradient(circle at 50% 20%, #000 30%, transparent 75%);
  }
  .shell{max-width:920px; margin:0 auto; padding:28px 20px 60px; position:relative; z-index:1;}
  .topbar{display:flex; align-items:center; justify-content:space-between; gap:16px; margin-bottom:22px;}
  .brand{display:flex; align-items:center; gap:12px;}
  .logo{
    width:46px;height:46px;border-radius:14px; display:grid;place-items:center;
    background:linear-gradient(135deg,var(--accent),var(--accent2));
    box-shadow:0 8px 26px rgba(255,77,90,.35); font-weight:800; font-size:20px; color:#fff;
  }
  .brand h1{font-size:18px; margin:0; font-weight:700; letter-spacing:.2px;}
  .brand p{margin:2px 0 0; color:var(--muted); font-size:12.5px;}
  .badge{
    font-family:"JetBrains Mono",monospace; font-size:11.5px; color:var(--muted);
    border:1px solid var(--border); background:rgba(255,255,255,.02);
    padding:7px 11px; border-radius:999px; display:flex; align-items:center; gap:7px;
  }
  .dot{width:7px;height:7px;border-radius:50%; background:var(--ok); box-shadow:0 0 10px var(--ok); animation:pulse 2s infinite;}
  @keyframes pulse{50%{opacity:.4}}

  .card{
    background:linear-gradient(180deg,rgba(255,255,255,.035),rgba(255,255,255,.01)), var(--card);
    border:1px solid var(--border); border-radius:var(--radius); box-shadow:var(--shadow);
    overflow:hidden;
  }
  .progress-wrap{padding:18px 22px 0;}
  .steps{display:flex; gap:8px; align-items:center;}
  .step-pill{flex:1; height:6px; border-radius:99px; background:#1a1f2a; overflow:hidden;}
  .step-pill i{display:block; height:100%; width:0; background:linear-gradient(90deg,var(--accent),var(--accent2)); transition:width .45s cubic-bezier(.4,0,.2,1);}
  .step-meta{display:flex; justify-content:space-between; margin-top:10px; font-size:12px; color:var(--dim); font-family:"JetBrains Mono",monospace;}

  .chat{
    padding:18px 22px 6px; display:flex; flex-direction:column; gap:10px;
    max-height:260px; overflow-y:auto; scrollbar-width:thin;
  }
  .chat::-webkit-scrollbar{width:6px}
  .chat::-webkit-scrollbar-thumb{background:#232a37;border-radius:99px}
  .msg{display:flex; gap:10px; animation:in .35s cubic-bezier(.2,.8,.2,1) both;}
  .msg.user{flex-direction:row-reverse;}
  .avatar{
    width:34px;height:34px;border-radius:11px; flex:0 0 34px; display:grid;place-items:center;
    font-weight:700; font-size:13px; color:#fff;
    background:linear-gradient(135deg,#2b3242,#1b202b); border:1px solid var(--border2);
  }
  .msg.bot .avatar{background:linear-gradient(135deg,var(--accent),var(--accent2)); border:none;}
  .bubble{
    padding:11px 14px; border-radius:14px; max-width:76%; font-size:14.5px; line-height:1.5;
    background:#141924; border:1px solid var(--border); color:#dde3ee;
  }
  .msg.user .bubble{background:linear-gradient(135deg,rgba(255,77,90,.18),rgba(255,122,69,.1)); border-color:rgba(255,77,90,.35);}
  @keyframes in{from{opacity:0; transform:translateY(8px)} to{opacity:1; transform:none}}

  .panel{padding:14px 22px 24px;}
  .stage{display:none; animation:in .35s cubic-bezier(.2,.8,.2,1) both;}
  .stage.active{display:block;}
  .label{font-size:12.5px; color:var(--muted); margin:0 0 8px; font-family:"JetBrains Mono",monospace;}
  .title{font-size:20px; font-weight:700; margin:0 0 14px;}
  .choices{display:grid; grid-template-columns:1fr 1fr; gap:12px;}
  .choice{
    display:flex; align-items:center; gap:14px; text-align:left;
    background:var(--card2); border:1px solid var(--border); border-radius:14px;
    padding:16px; cursor:pointer; color:var(--text); transition:.2s;
    font-family:inherit;
  }
  .choice:hover{border-color:var(--accent); transform:translateY(-2px); box-shadow:0 10px 30px rgba(255,77,90,.15);}
  .choice .ico{font-size:26px;}
  .choice b{display:block; font-size:15px;}
  .choice span{font-size:12.5px; color:var(--muted);}

  .grid{display:grid; gap:12px;}
  @media(min-width:640px){.grid.two{grid-template-columns:1fr 1fr;}}
  .field{display:flex; flex-direction:column; gap:7px;}
  .field label{font-size:12.5px; color:var(--muted);}
  input,textarea{
    background:#0d1119; border:1px solid var(--border); color:var(--text);
    border-radius:12px; padding:13px 14px; font:inherit; font-size:14.5px;
    outline:none; transition:.2s; width:100%;
  }
  input:focus,textarea:focus{border-color:var(--accent); box-shadow:0 0 0 3px rgba(255,77,90,.12);}
  textarea{min-height:92px; resize:vertical;}
  .btn{
    border:none; border-radius:12px; padding:14px 18px; font:inherit; font-weight:600;
    font-size:15px; cursor:pointer; transition:.2s; display:inline-flex; align-items:center; gap:8px;
  }
  .btn.primary{background:linear-gradient(135deg,var(--accent),var(--accent2)); color:#fff; width:100%; justify-content:center;}
  .btn.primary:hover{filter:brightness(1.08); transform:translateY(-1px); box-shadow:0 10px 30px rgba(255,77,90,.28);}
  .btn.ghost{background:#141924; border:1px solid var(--border); color:var(--text);}
  .btn.ghost:hover{border-color:var(--border2);}
  .row{display:flex; gap:10px; margin-top:16px; flex-wrap:wrap;}
  .row .btn{flex:1; justify-content:center;}

  .summary{background:#0d1119; border:1px solid var(--border); border-radius:14px; padding:16px; font-family:"JetBrains Mono",monospace; font-size:13px; line-height:1.8; white-space:pre-wrap;}
  .summary b{color:var(--accent2);}
  .success{text-align:center; padding:10px 0 4px;}
  .success .ring{
    width:74px;height:74px;border-radius:50%; margin:0 auto 16px; display:grid;place-items:center;
    background:rgba(40,199,111,.12); border:1px solid rgba(40,199,111,.4); font-size:34px; color:var(--ok);
    animation:pop .45s cubic-bezier(.2,1.4,.4,1) both;
  }
  @keyframes pop{from{transform:scale(.4); opacity:0} to{transform:scale(1); opacity:1}}
  .success h2{margin:0 0 6px; font-size:22px;}
  .success p{margin:0; color:var(--muted); font-size:14px;}
  .order-id{font-family:"JetBrains Mono",monospace; color:var(--accent2); font-weight:600;}
  .err{color:#ff6b74; font-size:12.5px; min-height:16px;}
  .hidden{display:none!important;}
</style>
</head>
<body>
<div class="shell">
  <div class="topbar">
    <div class="brand">
      <div class="logo">С</div>
      <div>
        <h1>Сергей</h1>
        <p>Приём заявок на работы</p>
      </div>
    </div>
    <div class="badge"><span class="dot"></span> online · локально</div>
  </div>

  <div class="card">
    <div class="progress-wrap">
      <div class="steps">
        <div class="step-pill"><i id="p1"></i></div>
        <div class="step-pill"><i id="p2"></i></div>
        <div class="step-pill"><i id="p3"></i></div>
        <div class="step-pill"><i id="p4"></i></div>
        <div class="step-pill"><i id="p5"></i></div>
        <div class="step-pill"><i id="p6"></i></div>
      </div>
      <div class="step-meta"><span id="step-name">Шаг 1 из 6</span><span id="step-pct">0%</span></div>
    </div>

    <div class="chat" id="chat"></div>

    <div class="panel">
      <!-- 1. тип -->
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

      <!-- 2. имя -->
      <div class="stage" id="s2">
        <p class="label">Контакты</p>
        <h2 class="title">Как к вам обращаться?</h2>
        <div class="field">
          <label>Имя</label>
          <input id="name" placeholder="Например, Алексей" autocomplete="name">
          <div class="err" id="err-name"></div>
        </div>
        <div class="row"><button class="btn primary" onclick="stepName()">Далее →</button></div>
      </div>

      <!-- 3. телефон -->
      <div class="stage" id="s3">
        <p class="label">Связь</p>
        <h2 class="title">Номер телефона</h2>
        <div class="field">
          <label>Телефон</label>
          <input id="phone" placeholder="+7 900 000-00-00" inputmode="tel" autocomplete="tel">
          <div class="err" id="err-phone"></div>
        </div>
        <div class="row">
          <button class="btn ghost" onclick="go(2)">← Назад</button>
          <button class="btn primary" onclick="stepPhone()">Далее →</button>
        </div>
      </div>

      <!-- 4. задача -->
      <div class="stage" id="s4">
        <p class="label">Описание</p>
        <h2 class="title">Что нужно сделать?</h2>
        <div class="field">
          <label>Задача</label>
          <textarea id="task" placeholder="Опишите объём работ: что, где, материалы, пожелания"></textarea>
          <div class="err" id="err-task"></div>
        </div>
        <div class="row">
          <button class="btn ghost" onclick="go(3)">← Назад</button>
          <button class="btn primary" onclick="stepTask()">Далее →</button>
        </div>
      </div>

      <!-- 5. сроки и бюджет -->
      <div class="stage" id="s5">
        <p class="label">Условия</p>
        <h2 class="title">Когда и за сколько?</h2>
        <div class="grid two">
          <div class="field">
            <label>Когда удобно</label>
            <input id="when" placeholder="Например, в течение месяца">
            <div class="err" id="err-when"></div>
          </div>
          <div class="field">
            <label>Бюджет</label>
            <input id="budget" placeholder="Например, 150 000 ₽">
            <div class="err" id="err-budget"></div>
          </div>
        </div>
        <div class="row">
          <button class="btn ghost" onclick="go(4)">← Назад</button>
          <button class="btn primary" onclick="stepTerms()">Показать сводку →</button>
        </div>
      </div>

      <!-- 6. проверка -->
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

      <!-- done -->
      <div class="stage" id="s7">
        <div class="success">
          <div class="ring">✓</div>
          <h2>Заявка принята</h2>
          <p>Номер: <span class="order-id" id="order-id">—</span></p>
          <p style="margin-top:8px">Ответит админ и напишет вам в личные сообщения.</p>
        </div>
        <div class="row"><button class="btn ghost" onclick="resetAll()">Оформить ещё одну</button></div>
      </div>
    </div>
  </div>
</div>

<script>
const state = { step:1, type:null, data:{} };

function addMsg(who, text){
  const chat = document.getElementById('chat');
  const wrap = document.createElement('div');
  wrap.className = 'msg ' + who;
  const av = document.createElement('div');
  av.className = 'avatar';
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
  addMsg('bot', 'Опишите, что нужно сделать.');
  go(4);
}

function stepTask(){
  const v = document.getElementById('task').value.trim();
  if(v.length < 5){ err('err-task','Опишите задачу подробнее (минимум 5 символов)'); return; }
  err('err-task','');
  state.data.task = v;
  addMsg('user', v);
  addMsg('bot', 'Когда удобно выполнить и какой бюджет?');
  go(5);
}

function stepTerms(){
  const w = document.getElementById('when').value.trim();
  const b = document.getElementById('budget').value.trim();
  if(!w){ err('err-when','Укажите срок'); return; }
  if(!b){ err('err-budget','Укажите бюджет'); return; }
  err('err-when',''); err('err-budget','');
  state.data.when = w;
  state.data.budget = b;
  addMsg('user', `${w} · ${b}`);
  addMsg('bot', 'Проверьте сводку — всё верно?');
  go(6);
}

function renderSummary(){
  const s =
`Тип работы: ${state.type}
Имя: ${state.data.name}
Телефон: ${state.data.phone}
Что делать: ${state.data.task}
Когда: ${state.data.when}
Бюджет: ${state.data.budget}`;
  document.getElementById('summary').textContent = s;
}

async function confirmOrder(){
  err('err-final','');
  try{
    const r = await fetch('/api/order', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({
        work_type: state.type,
        name: state.data.name,
        phone: state.data.phone,
        task: state.data.task,
        when: state.data.when,
        budget: state.data.budget,
      })
    });
    const data = await r.json();
    if(!r.ok){ err('err-final', data.detail || ('Ошибка ' + r.status)); return; }
    document.getElementById('order-id').textContent = data.id;
    setProgress(7);
    show('s7');
    addMsg('bot', 'Заявка №' + data.id + ' принята. Ответит админ и напишет вам в личные сообщения.');
  }catch(e){
    err('err-final', 'Ошибка соединения: ' + e);
  }
}

function resetAll(){
  state.step = 1; state.type = null; state.data = {};
  ['name','phone','task','when','budget'].forEach(id=>document.getElementById(id).value='');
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))