# -*- coding: utf-8 -*-
"""대화창 HTML (ui.py가 띄움). 글자는 L 사전으로 (한국어 / English)."""
from i18n import _t, is_en  # noqa: E402  (언어: 한국어/English)

import json


def strings():
    return {
        "ask_anything": _t('무엇이든 물어보세요'),
        "empty_hint": _t('글로 쓰거나, 무전 버튼 · 단축키 · 휠 버튼을 누르고 말하세요.'),
        "s1": _t('연료 몇 랩 남았어?'), "s2": _t('앞차랑 간격 줄고 있어?'),
        "s3": _t('타이어 온도 어때?'), "s4": _t('이번 세션 내 평균 랩타임은?'),
        "placeholder": _t('질문 입력'), "send": _t('보내기'), "talk": _t('누르고 말하기'),
        "listening": _t('듣는 중'), "thinking": _t('생각하는 중'), "stop": _t('누르면 멈춰요'),
        "waiting": _t('iRacing 기다리는 중'), "driving": _t('주행 중'), "not_driving": _t('차 밖'),
        "no_key": _t('AI 키를 넣어야 대답할 수 있어요.'), "open_settings": _t('설정 열기'),
        "settings": _t('설정'), "done": _t('완료'), "me": _t('나'), "engineer": _t('엔지니어'),
        "busy": _t('이전 질문에 대답하는 중이에요'),
        "sec_lang": _t('언어'), "ui_lang": _t('화면 · 음성 언어'), "lang_note": _t('바꾸면 프로그램이 다시 켜져요.'),
        "sec_voiceq": _t('음성 질문'), "hotkey": _t('단축키'), "press_key": _t('키 누르기'),
        "press_now": _t('원하는 키를 누르세요'), "wheel": _t('휠 버튼'), "assign": _t('지정'), "clear": _t('지우기'),
        "press_wheel": _t('휠에서 버튼을 누르세요'),
        "voiceq_note": _t('누르면 녹음이 시작되고 말이 끝나면 자동으로 멈춰요. F5는 iRacing 정보 창 키와 겹칠 수 있어요.'),
        "sec_answer": _t('대답'), "voice_enabled": _t('소리로 읽어 주기'),
        "speak_text": _t('글로 물어봐도 소리로'), "voice": _t('목소리'), "rate": _t('말하기 속도'),
        "radio": _t('무전 효과'), "preview": _t('미리 듣기'),
        "sec_devices": _t('마이크 · 스피커'), "mic": _t('마이크'), "speaker": _t('스피커'),
        "sec_ai": _t('AI 키'),
        "ai_note": _t('무료 키 하나면 충분해요. Groq 추천 (카드 없이 가입, 가장 빨라요). 키는 비밀번호와 같아서 다른 사람에게 보여주면 안 돼요.'),
        "free": _t('무료'), "paid": _t('유료'), "get_key": _t('키 받기'), "paste_key": _t('키 붙여넣기'),
        "ai_first": _t('먼저 쓸 AI'), "free_first": _t('무료 AI 먼저'), "claude_first": _t('Claude 먼저'),
        "openai_first": _t('ChatGPT 먼저'), "connected_ai": _t('연결됨'), "none": _t('없음'),
        "sec_custom": _t('부탁'),
        "custom_note": _t('AI가 항상 지킬 규칙. 예: 랩타임은 초만 말해줘 / 연료는 갤런으로'),
        "sec_window": _t('창과 업데이트'), "on_top": _t('항상 위에 보이기'), "check_updates": _t('켤 때 업데이트 확인'),
        "saved": _t('저장했어요'), "restarting": _t('다시 켜는 중...'),
        "update_ready": _t('새 버전이 있어요'), "update_now": _t('업데이트'), "later": _t('나중에'),
        "updating": _t('받는 중... 끝나면 자동으로 다시 켜져요'),
        "clear_chat": _t('대화 지우기'), "sim": _t('가짜 레이스'),
    }


def page():
    L = json.dumps(strings(), ensure_ascii=False)
    lang = "en" if is_en() else "ko"
    return PAGE.replace("__L__", L).replace("__LANG__", lang)


PAGE = r"""<!DOCTYPE html>
<html lang="__LANG__"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{
  --base:#1B1C1F; --surface:#232427; --raised:#2C2D31; --field:#303136;
  --line:rgba(255,255,255,.07); --text:#F2F2F4; --sub:#9A9BA2; --faint:#67686F;
  --accent:#FF7500; --accent-soft:rgba(255,117,0,.14); --ok:#34C759; --bad:#FF6961;
  --r-s:8px; --r-m:12px; --r-l:20px;
  --font:"Segoe UI Variable Text","Segoe UI","Malgun Gothic","Apple SD Gothic Neo",system-ui,sans-serif;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:var(--base);color:var(--text);font:15px/1.5 var(--font);
  -webkit-font-smoothing:antialiased;overflow:clip;user-select:none;word-break:keep-all;overflow-wrap:anywhere}
button,input,select,textarea{font:inherit;color:inherit}
button{cursor:pointer;border:0;background:none}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.app{display:grid;grid-template-rows:auto minmax(0,1fr) auto;grid-template-columns:minmax(0,1fr);height:100%}

/* 위: 연결 상태 */
header{display:flex;align-items:center;gap:12px;padding:12px 14px 10px 18px;border-bottom:1px solid var(--line)}
.where{flex:1;min-width:0}
.track{font-size:14px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sub{font-size:12px;color:var(--sub);display:flex;align-items:center;gap:6px}
.dot{width:7px;height:7px;border-radius:50%;background:var(--faint)}
.dot.on{background:var(--ok);box-shadow:0 0 0 3px rgba(52,199,89,.18)}
.icon-btn{width:34px;height:34px;border-radius:var(--r-s);display:grid;place-items:center;color:var(--sub)}
.icon-btn:hover{background:var(--raised);color:var(--text)}
.icon-btn svg{width:19px;height:19px}

/* 가운데: 대화 */
main{overflow-y:auto;padding:22px 20px 8px;scroll-behavior:smooth;user-select:text}
main::-webkit-scrollbar{width:8px}main::-webkit-scrollbar-thumb{background:var(--raised);border-radius:4px}
.empty{height:100%;display:flex;flex-direction:column;justify-content:center;gap:14px;padding:0 4px 40px}
.empty h1{font-size:24px;font-weight:600;letter-spacing:-.01em}
.empty p{color:var(--sub);font-size:14px;max-width:38ch}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px}
.chip{padding:8px 13px;border-radius:999px;background:var(--surface);border:1px solid var(--line);font-size:13.5px}
.chip:hover{background:var(--raised)}
.msg{margin:0 0 18px;max-width:100%}
.msg.user{display:flex;justify-content:flex-end}
.msg.user .body{background:var(--raised);padding:9px 14px;border-radius:var(--r-l) var(--r-l) 6px var(--r-l);max-width:82%}
.msg.assistant .body{font-size:16px;line-height:1.55;max-width:60ch;white-space:pre-wrap}
.msg.error .body{color:var(--bad);font-size:14px}
.who{font-size:11.5px;color:var(--faint);margin-bottom:3px}
.msg.user .who{display:none}
.notice{display:flex;align-items:center;gap:10px;margin:0 0 16px;padding:12px 14px;border-radius:var(--r-m);
  background:var(--accent-soft);font-size:14px}
.notice .grow{flex:1}
.link{color:var(--accent);font-weight:600}

/* 아래: 입력 + 무전 버튼 */
footer{padding:10px 14px 12px}
.status{min-height:18px;font-size:12px;color:var(--sub);padding:0 6px 6px}
.composer{display:flex;align-items:center;gap:10px;min-width:0}
.ptt{position:relative;flex:none;height:48px;min-width:48px;border-radius:999px;background:var(--accent);color:#1B1C1F;
  display:flex;align-items:center;justify-content:center;gap:8px;padding:0 14px;font-weight:600;font-size:14px;
  transition:min-width .25s ease,background .2s}
.ptt svg{width:20px;height:20px;flex:none}
.ptt .bars{display:none;align-items:center;gap:3px;height:20px}
.ptt .bars i{display:block;width:3px;border-radius:2px;background:#1B1C1F;height:4px;transition:height .08s}
.ptt.rec{min-width:132px;background:#FF8A26}
.ptt.rec .bars{display:flex}.ptt.rec .mic{display:none}
.ptt.busy{background:var(--raised);color:var(--sub)}
.ptt .label{white-space:nowrap}
.field{flex:1;min-width:0;display:flex;align-items:center;background:var(--field);border-radius:999px;padding:0 6px 0 16px;height:44px;
  border:1px solid transparent}
.field:focus-within{border-color:rgba(255,117,0,.5)}
.field input{flex:1;min-width:0;background:none;border:0;outline:0;height:100%;font-size:15px}
.field input::placeholder{color:var(--faint)}
.send{width:32px;height:32px;border-radius:50%;display:grid;place-items:center;background:var(--text);color:var(--base)}
.send:disabled{background:var(--raised);color:var(--faint);cursor:default}
.send svg{width:16px;height:16px}
.credit{font-size:10.5px;color:var(--faint);text-align:right;padding:6px 4px 0}

/* 설정 시트 */
.scrim{position:fixed;inset:0;background:rgba(0,0,0,.45);opacity:0;pointer-events:none;transition:opacity .2s}
.sheet{position:fixed;top:0;right:0;bottom:0;width:min(440px,100%);background:var(--base);border-left:1px solid var(--line);
  transform:translateX(100%);transition:transform .28s cubic-bezier(.2,.8,.2,1),visibility 0s .28s;visibility:hidden;display:flex;flex-direction:column}
.open .scrim{opacity:1;pointer-events:auto}.open .sheet{transform:none;visibility:visible;transition:transform .28s cubic-bezier(.2,.8,.2,1)}
.sheet-head{display:flex;align-items:center;padding:14px 14px 10px 20px}
.sheet-head h2{flex:1;font-size:20px;font-weight:600}
.btn{padding:7px 14px;border-radius:var(--r-s);background:var(--raised);font-size:14px}
.btn.primary{background:var(--accent);color:#1B1C1F;font-weight:600}
.btn.small{padding:5px 11px;font-size:13px}
.sheet-body{overflow-y:auto;padding:4px 16px 28px;user-select:text}
.group-title{font-size:13px;color:var(--sub);padding:18px 6px 7px}
.group{background:var(--surface);border-radius:var(--r-m);overflow:hidden}
.row{display:flex;align-items:center;gap:12px;min-height:46px;padding:8px 14px;border-top:1px solid var(--line)}
.row:first-child{border-top:0}
.row .name{flex:1;min-width:0}
.row .name small{display:block;font-size:12px;color:var(--faint)}
.note{font-size:12.5px;color:var(--faint);padding:7px 6px 0;line-height:1.45}
select,.text-in{background:var(--field);border:0;border-radius:var(--r-s);padding:6px 10px;max-width:220px;font-size:13.5px;outline:0}
.text-in{width:190px}
textarea{width:100%;min-height:92px;background:var(--field);border:0;border-radius:var(--r-s);padding:10px 12px;resize:vertical;
  outline:0;font-size:14px;line-height:1.5}
.switch{position:relative;width:44px;height:26px;flex:none}
.switch input{position:absolute;opacity:0;width:100%;height:100%;margin:0;cursor:pointer}
.switch span{position:absolute;inset:0;border-radius:999px;background:#48494F;transition:background .2s;pointer-events:none}
.switch span::after{content:"";position:absolute;top:3px;left:3px;width:20px;height:20px;border-radius:50%;background:#fff;
  transition:transform .2s;box-shadow:0 1px 3px rgba(0,0,0,.3)}
.switch input:checked+span{background:var(--accent)}
.switch input:checked+span::after{transform:translateX(18px)}
.switch input:focus-visible+span{outline:2px solid var(--accent);outline-offset:2px}
.seg{display:flex;background:var(--field);border-radius:var(--r-s);padding:2px}
.seg button{padding:5px 14px;border-radius:6px;font-size:13.5px;color:var(--sub)}
.seg button.on{background:var(--raised);color:var(--text)}
.tag{font-size:11px;padding:2px 7px;border-radius:999px;background:var(--raised);color:var(--sub);margin-left:6px;vertical-align:1px}
.tag.ok{background:rgba(52,199,89,.16);color:var(--ok)}
.toast{position:fixed;left:50%;bottom:92px;transform:translate(-50%,12px);background:var(--text);color:var(--base);
  padding:8px 16px;border-radius:999px;font-size:13.5px;opacity:0;transition:.2s;pointer-events:none}
.toast.show{opacity:1;transform:translate(-50%,0)}

/* 언어 고르기 */
.lang{position:fixed;inset:0;background:var(--base);display:none;flex-direction:column;justify-content:center;padding:0 28px;gap:10px}
.lang.show{display:flex}
.lang h1{font-size:26px;font-weight:600;line-height:1.25}
.lang p{color:var(--sub);font-size:14px}
.lang .pick{display:flex;flex-direction:column;gap:10px;margin-top:22px}
.lang .pick button{height:54px;border-radius:var(--r-m);background:var(--surface);border:1px solid var(--line);font-size:17px;
  text-align:left;padding:0 18px}
.lang .pick button:hover{border-color:var(--accent)}
@media (prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto!important}}
</style></head>
<body>
<div class="app" id="app">
  <header>
    <div class="where">
      <div class="track" id="track"></div>
      <div class="sub"><span class="dot" id="dot"></span><span id="sess"></span></div>
    </div>
    <button class="icon-btn" id="clearBtn" aria-label="clear"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M4 7h16M9 7V4.8h6V7M6.5 7l1 12.2h9l1-12.2"/></svg></button>
    <button class="icon-btn" id="setBtn" aria-label="settings"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg></button>
  </header>
  <main id="chat"></main>
  <footer>
    <div class="status" id="status"></div>
    <div class="composer">
      <button class="ptt" id="ptt">
        <svg class="mic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21"/></svg>
        <span class="bars" id="bars"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></span>
        <span class="label" id="pttLabel"></span>
      </button>
      <form class="field" id="form">
        <input id="q" autocomplete="off">
        <button class="send" id="send" type="submit" disabled><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5.5 11.5 12 5l6.5 6.5"/></svg></button>
      </form>
    </div>
    <div class="credit" id="credit"></div>
  </footer>
</div>
<div class="scrim" id="scrim"></div>
<aside class="sheet" id="sheet" aria-label="settings">
  <div class="sheet-head"><h2 id="setTitle"></h2><button class="btn primary" id="doneBtn"></button></div>
  <div class="sheet-body" id="setBody"></div>
</aside>
<div class="lang" id="lang">
  <h1>언어를 고르세요<br>Choose your language</h1>
  <p>나중에 설정에서 바꿀 수 있어요 / You can change it later in Settings</p>
  <div class="pick"><button data-l="ko">한국어</button><button data-l="en">English</button></div>
</div>
<div class="toast" id="toast"></div>
<script>
const L = __L__;
const $ = s => document.querySelector(s);
let api = null, last = 0, busy = false, rec = false, hello = {}, S = null, hasMsg = false, noKeyShown = false;
const esc = t => String(t).replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));

function toast(t){const e=$('#toast');e.textContent=t;e.classList.add('show');clearTimeout(e._t);e._t=setTimeout(()=>e.classList.remove('show'),1800)}

function empty(){
  const c=$('#chat');
  c.innerHTML=`<div class="empty"><h1>${esc(L.ask_anything)}</h1><p>${esc(L.empty_hint)}</p>
    <div class="chips">${[L.s1,L.s2,L.s3,L.s4].map(s=>`<button class="chip">${esc(s)}</button>`).join('')}</div></div>`;
  c.querySelectorAll('.chip').forEach(b=>b.onclick=()=>ask(b.textContent));
}
function add(m){
  const c=$('#chat');
  if(!hasMsg){c.innerHTML='';hasMsg=true}
  const d=document.createElement('div');
  d.className='msg '+m.role;
  const who=m.role==='assistant'?L.engineer:(m.role==='error'?'':L.me);
  d.innerHTML=(who?`<div class="who">${esc(who)} ${esc(m.t||'')}</div>`:'')+`<div class="body">${esc(m.text)}</div>`;
  c.appendChild(d); c.scrollTop=c.scrollHeight;
}
function noKey(){
  if(noKeyShown)return; noKeyShown=true;
  const c=$('#chat');
  const n=document.createElement('div'); n.className='notice'; n.id='nokey';
  n.innerHTML=`<span class="grow">${esc(L.no_key)}</span><button class="link">${esc(L.open_settings)}</button>`;
  n.querySelector('button').onclick=openSettings;
  c.prepend(n);
}
async function ask(text){
  text=(text||'').trim(); if(!text)return;
  const r=await api.ask(text);
  if(!r.ok)toast(r.why||L.busy); else {$('#q').value='';$('#send').disabled=true}
}

async function poll(){
  try{
    const s=await api.state(last);
    $('#dot').classList.toggle('on',s.connected);
    $('#track').textContent=s.connected?(s.track||'iRacing'):L.waiting;
    $('#sess').textContent=s.connected?[s.session,s.driving?L.driving:L.not_driving].filter(Boolean).join(', '):(hello.sim?L.sim:'');
    for(const m of s.messages){add(m);last=m.id}
    busy=s.busy; rec=s.recording;
    const p=$('#ptt');
    p.classList.toggle('rec',rec); p.classList.toggle('busy',busy&&!rec);
    $('#pttLabel').textContent=rec?L.listening:(busy?L.thinking:'');
    if(rec){const bars=[...document.querySelectorAll('#bars i')];bars.forEach((b,i)=>{
      const k=[.5,.8,1,.9,.7,.85,.55][i];b.style.height=(4+Math.min(16,s.level*16*k+Math.random()*3*s.level))+'px'})}
    $('#status').textContent=rec?L.stop:(s.status||'');
    if(!s.ai.length)noKey(); else {const n=$('#nokey'); if(n){n.remove();noKeyShown=false}}
    if(s.update&&!$('#upd'))showUpdate(s.update);
  }catch(e){}
  setTimeout(poll, rec?80:250);
}
function showUpdate(u){
  const n=document.createElement('div'); n.className='notice'; n.id='upd';
  n.innerHTML=`<span class="grow">${esc(L.update_ready)} (v${esc(u.latest||'')})</span><button class="btn small primary">${esc(L.update_now)}</button><button class="btn small">${esc(L.later)}</button>`;
  const [go,later]=n.querySelectorAll('button');
  go.onclick=async()=>{n.querySelector('.grow').textContent=L.updating;go.disabled=later.disabled=true;const r=await api.do_update();if(!r.ok){n.querySelector('.grow').textContent=r.why||'Update failed'}};
  later.onclick=()=>n.remove();
  $('#chat').prepend(n);
}

/* ---------- 설정 ---------- */
function sw(key,on){return `<label class="switch"><input type="checkbox" data-k="${key}" ${on?'checked':''}><span></span></label>`}
function sel(key,opts,cur){return `<select data-k="${key}">${opts.map(o=>{const [v,t]=Array.isArray(o)?o:[o,o];return `<option value="${esc(v)}" ${v===cur?'selected':''}>${esc(t)}</option>`}).join('')}</select>`}
function group(title,rows,note){return `<div class="group-title">${esc(title)}</div><div class="group">${rows.join('')}</div>${note?`<div class="note">${esc(note)}</div>`:''}`}
function row(name,ctrl,small){return `<div class="row"><div class="name">${name}${small?`<small>${esc(small)}</small>`:''}</div>${ctrl}</div>`}

async function openSettings(){
  S=await api.get_settings();
  const k=S.keys.map(x=>row(`${esc(x.name)}<span class="tag ${S.ai_ready.includes(x.key.replace('_api_key','').replace('anthropic','claude'))?'ok':''}">${S.ai_ready.includes(x.key.replace('_api_key','').replace('anthropic','claude'))?esc(L.connected_ai):esc(x.kind==='free'?L.free:L.paid)}</span>`,
     `<input class="text-in" data-key="${x.key}" placeholder="${esc(L.paste_key)}" value="${esc(x.masked)}"><button class="btn small" data-url="${esc(x.url)}">${esc(L.get_key)}</button>`));
  $('#setBody').innerHTML=
    group(L.sec_lang,[row(esc(L.ui_lang),`<div class="seg" id="langSeg"><button data-l="ko" class="${S.language==='ko'?'on':''}">한국어</button><button data-l="en" class="${S.language==='en'?'on':''}">English</button></div>`)],L.lang_note)+
    group(L.sec_voiceq,[
      row(esc(L.hotkey),`<input class="text-in" style="width:110px" data-k="hotkey" value="${esc(S.hotkey)}"><button class="btn small" id="capKey">${esc(L.press_key)}</button>`),
      row(`${esc(L.wheel)}<small id="wheelTxt">${esc(S.wheel)}</small>`,`<button class="btn small" id="capWheel">${esc(L.assign)}</button><button class="btn small" id="clrWheel">${esc(L.clear)}</button>`)],L.voiceq_note)+
    group(L.sec_answer,[
      row(esc(L.voice_enabled),sw('voice_enabled',S.voice_enabled)),
      row(esc(L.speak_text),sw('speak_text_answers',S.speak_text_answers)),
      row(esc(L.voice),sel('edge_voice',S.voices,S.edge_voice)),
      row(esc(L.rate),sel('edge_rate',['-10%','+0%','+10%','+20%','+30%'],S.edge_rate)),
      row(esc(L.radio),sw('radio_effect',S.radio_effect)),
      row('',`<button class="btn small" id="prev">${esc(L.preview)}</button>`)])+
    group(L.sec_devices,[row(esc(L.mic),sel('audio_input_device',S.inputs,S.audio_input_device)),
                         row(esc(L.speaker),sel('audio_output_device',S.outputs,S.audio_output_device))])+
    group(L.sec_ai,[...k,row(esc(L.ai_first),sel('ai_first',[['',L.free_first],['claude',L.claude_first],['openai',L.openai_first]],S.ai_first))],L.ai_note)+
    group(L.sec_custom,[`<div class="row"><textarea data-k="custom_instructions">${esc(S.custom_instructions)}</textarea></div>`],L.custom_note)+
    group(L.sec_window,[row(esc(L.on_top),sw('always_on_top',S.always_on_top)),row(esc(L.check_updates),sw('check_updates',S.check_updates))])+
    `<div class="note" style="padding-top:22px">${esc(hello.app)} v${esc(hello.version)} · ${esc(hello.credit)}</div>`;
  const b=$('#setBody');
  b.querySelectorAll('[data-url]').forEach(x=>x.onclick=()=>api.open_url(x.dataset.url));
  b.querySelectorAll('#langSeg button').forEach(x=>x.onclick=()=>{b.querySelectorAll('#langSeg button').forEach(y=>y.classList.toggle('on',y===x))});
  $('#capKey').onclick=async e=>{const t=e.target;t.textContent=L.press_now;const r=await api.capture_key();t.textContent=L.press_key;
    if(r.ok)b.querySelector('[data-k=hotkey]').value=r.key; else toast(r.why)};
  $('#capWheel').onclick=async e=>{const t=e.target;t.textContent=L.press_wheel;const r=await api.capture_wheel();t.textContent=L.assign;
    if(r.ok)$('#wheelTxt').textContent=r.wheel; else toast(r.why)};
  $('#clrWheel').onclick=async()=>{const r=await api.clear_wheel();$('#wheelTxt').textContent=r.wheel};
  $('#prev').onclick=()=>api.preview_voice({edge_voice:b.querySelector('[data-k=edge_voice]').value,
     edge_rate:b.querySelector('[data-k=edge_rate]').value,radio_effect:b.querySelector('[data-k=radio_effect]').checked,
     audio_output_device:b.querySelector('[data-k=audio_output_device]').value});
  document.body.classList.add('open');
  $('#doneBtn').focus();
}
async function saveSettings(){
  const b=$('#setBody'), out={};
  b.querySelectorAll('[data-k]').forEach(e=>{out[e.dataset.k]=e.type==='checkbox'?e.checked:e.value});
  b.querySelectorAll('[data-key]').forEach(e=>{const orig=S.keys.find(x=>x.key===e.dataset.key);if(e.value!==orig.masked)out[e.dataset.key]=e.value});
  const l=b.querySelector('#langSeg button.on'); if(l)out.language=l.dataset.l;
  const r=await api.save_settings(out);
  document.body.classList.remove('open');
  toast(r.restart?L.restarting:L.saved);
}

async function start(){
  api=window.pywebview.api;
  hello=await api.hello();
  $('#q').placeholder=L.placeholder; $('#setTitle').textContent=L.settings; $('#doneBtn').textContent=L.done;
  $('#credit').textContent=hello.credit;
  $('#ptt').title=L.talk+' ('+hello.hotkey+')';
  empty();
  if(hello.need_language){$('#lang').classList.add('show')}
  poll();
}
$('#lang').querySelectorAll('button').forEach(b=>b.onclick=async()=>{const r=await api.choose_language(b.dataset.l);
  if(r.restart){$('#lang').innerHTML='<p style="text-align:center">Restarting...</p>'}else $('#lang').classList.remove('show')});
$('#form').onsubmit=e=>{e.preventDefault();ask($('#q').value)};
$('#q').oninput=e=>$('#send').disabled=!e.target.value.trim();
$('#ptt').onclick=()=>api.voice();
$('#setBtn').onclick=openSettings;
$('#doneBtn').onclick=saveSettings;
$('#scrim').onclick=saveSettings;
$('#clearBtn').onclick=()=>{api.clear_chat();hasMsg=false;empty()};
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&document.body.classList.contains('open'))saveSettings()});
if(window.pywebview&&window.pywebview.api)start(); else window.addEventListener('pywebviewready',start);
</script>
</body></html>"""
