#!/usr/bin/env python3
"""Omni-Agent — premium web UI.

Run:  python web.py    then open http://localhost:8000

Single-file server: stdlib only (no Flask), same Agent the CLI uses.
Generated images/videos are served from /outputs.
"""

from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from omni.agent import Agent

AGENT = Agent()

# ---------------------------------------------------------------------------
# HTML — the entire single-page app
# ---------------------------------------------------------------------------

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Omni Agent</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;450;500;600&display=swap" rel="stylesheet">
<style>
/* ── reset ── */
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}

/* ── tokens ── */
:root{
  --bg:#0d0d0f;
  --surface:#161618;
  --surface-2:#1c1c1f;
  --surface-3:#242428;
  --border:#2a2a2e;
  --border-soft:rgba(255,255,255,.06);
  --text:#ececec;
  --text-2:#a0a0a8;
  --text-3:#606068;
  --accent:#7c5cfc;
  --accent-2:#5a3fcc;
  --accent-glow:rgba(124,92,252,.18);
  --user-bubble:#1a1a2e;
  --user-border:#2e2e52;
  --bot-bubble:#161618;
  --bot-border:#2a2a2e;
  --green:#22c55e;
  --red:#ef4444;
  --yellow:#f59e0b;
  --font:'Inter',system-ui,-apple-system,sans-serif;
  --radius:14px;
  --radius-sm:8px;
  --shadow:0 4px 24px rgba(0,0,0,.45);
}

/* ── layout ── */
html,body{height:100%;overflow:hidden}
body{
  font-family:var(--font);
  background:var(--bg);
  color:var(--text);
  display:flex;
  flex-direction:column;
  font-size:15px;
  line-height:1.6;
  -webkit-font-smoothing:antialiased;
}

/* ── sidebar ── */
#sidebar{
  position:fixed;
  top:0;left:0;bottom:0;
  width:260px;
  background:var(--surface);
  border-right:1px solid var(--border);
  display:flex;
  flex-direction:column;
  z-index:100;
  transform:translateX(0);
  transition:transform .25s ease;
}
#sidebar.hidden{transform:translateX(-260px)}

.sidebar-header{
  padding:20px 18px 16px;
  border-bottom:1px solid var(--border);
}
.logo{
  display:flex;
  align-items:center;
  gap:10px;
  font-size:17px;
  font-weight:600;
  color:var(--text);
  letter-spacing:-.2px;
}
.logo-icon{
  width:30px;height:30px;
  background:linear-gradient(135deg,var(--accent),var(--accent-2));
  border-radius:8px;
  display:flex;align-items:center;justify-content:center;
  font-size:15px;
  flex-shrink:0;
}

.new-chat-btn{
  margin:12px 18px 0;
  display:flex;align-items:center;gap:8px;
  padding:9px 14px;
  background:transparent;
  border:1px solid var(--border);
  border-radius:var(--radius-sm);
  color:var(--text-2);
  font-family:var(--font);
  font-size:13.5px;
  cursor:pointer;
  transition:all .15s;
  width:calc(100% - 36px);
}
.new-chat-btn:hover{background:var(--surface-2);color:var(--text);border-color:var(--border)}
.new-chat-btn svg{flex-shrink:0}

/* capabilities panel */
.caps-section{
  padding:16px 18px 0;
  flex:1;
  overflow-y:auto;
}
.caps-label{
  font-size:11px;
  font-weight:600;
  letter-spacing:.8px;
  text-transform:uppercase;
  color:var(--text-3);
  margin-bottom:10px;
}
.cap-row{
  display:flex;align-items:center;gap:9px;
  padding:7px 0;
  font-size:13px;
  color:var(--text-2);
  border-bottom:1px solid var(--border-soft);
}
.cap-row:last-child{border-bottom:none}
.cap-dot{
  width:7px;height:7px;
  border-radius:50%;
  flex-shrink:0;
}
.cap-dot.on{background:var(--green);box-shadow:0 0 6px rgba(34,197,94,.4)}
.cap-dot.off{background:var(--text-3)}
.cap-name{font-weight:500;color:var(--text)}

/* mode chips in sidebar */
.modes-section{
  padding:16px 18px;
  border-top:1px solid var(--border);
}
.mode-chip{
  display:flex;align-items:center;gap:8px;
  padding:8px 10px;
  border-radius:var(--radius-sm);
  font-size:13px;
  color:var(--text-2);
  cursor:pointer;
  transition:all .12s;
  margin-bottom:2px;
}
.mode-chip:hover,.mode-chip.active{background:var(--surface-3);color:var(--text)}
.mode-chip .chip-icon{font-size:14px;width:20px;text-align:center}

/* ── main area ── */
#main{
  margin-left:260px;
  display:flex;
  flex-direction:column;
  height:100vh;
  transition:margin-left .25s ease;
}
#main.full{margin-left:0}

/* topbar */
#topbar{
  display:flex;align-items:center;
  padding:0 20px;
  height:54px;
  border-bottom:1px solid var(--border);
  background:var(--bg);
  flex-shrink:0;
  gap:12px;
}
#menu-btn{
  width:34px;height:34px;
  border:none;background:transparent;
  color:var(--text-2);
  cursor:pointer;
  border-radius:6px;
  display:flex;align-items:center;justify-content:center;
  transition:background .12s;
  flex-shrink:0;
}
#menu-btn:hover{background:var(--surface-2)}
.topbar-title{
  font-size:14px;
  font-weight:500;
  color:var(--text);
  flex:1;
}
.model-badge{
  font-size:12px;
  color:var(--text-3);
  background:var(--surface-2);
  border:1px solid var(--border);
  border-radius:20px;
  padding:3px 10px;
  font-weight:450;
}

/* ── messages ── */
#msgs{
  flex:1;
  overflow-y:auto;
  padding:24px 0 8px;
  scroll-behavior:smooth;
}
#msgs::-webkit-scrollbar{width:6px}
#msgs::-webkit-scrollbar-track{background:transparent}
#msgs::-webkit-scrollbar-thumb{background:var(--surface-3);border-radius:3px}

.msg-wrap{
  max-width:760px;
  margin:0 auto;
  padding:4px 24px;
}

.msg{
  display:flex;
  gap:14px;
  padding:10px 0;
  animation:fadeUp .2s ease;
}
@keyframes fadeUp{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:translateY(0)}}

.msg-avatar{
  width:30px;height:30px;
  border-radius:50%;
  flex-shrink:0;
  display:flex;align-items:center;justify-content:center;
  font-size:13px;
  font-weight:600;
  margin-top:2px;
}
.msg-avatar.user{
  background:linear-gradient(135deg,#3b82f6,#1d4ed8);
  color:#fff;
}
.msg-avatar.bot{
  background:linear-gradient(135deg,var(--accent),var(--accent-2));
  color:#fff;
  font-size:14px;
}

.msg-body{flex:1;min-width:0}

.msg-meta{
  font-size:12px;
  color:var(--text-3);
  margin-bottom:5px;
  font-weight:500;
  display:flex;align-items:center;gap:8px;
}
.intent-tag{
  font-size:10.5px;
  font-weight:600;
  letter-spacing:.4px;
  text-transform:uppercase;
  padding:2px 7px;
  border-radius:4px;
  background:var(--surface-3);
  color:var(--text-2);
}
.intent-tag.image{background:rgba(234,88,12,.15);color:#fb923c}
.intent-tag.video{background:rgba(124,58,237,.15);color:#a78bfa}
.intent-tag.code{background:rgba(20,184,166,.15);color:#2dd4bf}
.intent-tag.research{background:rgba(245,158,11,.15);color:#fbbf24}
.intent-tag.chat{background:rgba(99,102,241,.12);color:#818cf8}

.msg-text{
  color:var(--text);
  line-height:1.7;
  white-space:pre-wrap;
  word-break:break-word;
}

/* code blocks */
.msg-text code{
  background:var(--surface-3);
  padding:2px 6px;
  border-radius:4px;
  font-family:'JetBrains Mono','Fira Code',monospace;
  font-size:13px;
  color:#7dd3fc;
}
.code-block-wrap{
  margin:12px 0;
  border-radius:var(--radius-sm);
  overflow:hidden;
  border:1px solid var(--border);
  background:var(--surface-2);
}
.code-block-header{
  display:flex;align-items:center;justify-content:space-between;
  padding:8px 14px;
  background:var(--surface-3);
  border-bottom:1px solid var(--border);
}
.code-block-lang{
  font-size:12px;
  font-weight:600;
  letter-spacing:.3px;
  text-transform:uppercase;
  color:var(--text-3);
}
.copy-code-btn{
  font-size:12px;
  color:var(--text-3);
  background:none;
  border:none;
  cursor:pointer;
  font-family:var(--font);
  padding:3px 8px;
  border-radius:4px;
  transition:all .12s;
}
.copy-code-btn:hover{background:var(--surface);color:var(--text)}
.code-block-body{
  padding:16px;
  overflow-x:auto;
  font-family:'JetBrains Mono','Fira Code',monospace;
  font-size:13px;
  line-height:1.65;
  color:#c9d1d9;
}

/* media */
.msg-media{margin-top:12px}
.msg-media img{
  max-width:480px;
  width:100%;
  border-radius:var(--radius);
  border:1px solid var(--border);
  display:block;
}
.msg-media video{
  max-width:480px;
  width:100%;
  border-radius:var(--radius);
  display:block;
}
.site-preview{
  margin-top:10px;
  border:1px solid var(--border);
  border-radius:var(--radius);
  overflow:hidden;
}
.site-preview-bar{
  display:flex;align-items:center;gap:10px;
  padding:9px 14px;
  background:var(--surface-2);
  border-bottom:1px solid var(--border);
}
.site-preview-dots{display:flex;gap:5px}
.site-preview-dots span{
  width:10px;height:10px;
  border-radius:50%;
  background:var(--surface-3);
}
.site-preview-dots span:nth-child(1){background:#ef4444}
.site-preview-dots span:nth-child(2){background:#f59e0b}
.site-preview-dots span:nth-child(3){background:#22c55e}
.site-preview-url{
  font-size:12px;
  color:var(--text-3);
  flex:1;
  background:var(--surface-3);
  padding:4px 10px;
  border-radius:5px;
  text-align:center;
}
.site-preview-link{
  font-size:12px;
  color:var(--accent);
  text-decoration:none;
  white-space:nowrap;
}
.site-preview-link:hover{text-decoration:underline}
.site-preview iframe{
  width:100%;
  height:440px;
  border:none;
  background:#fff;
  display:block;
}

/* thinking bubble */
.thinking{
  display:flex;align-items:center;gap:6px;
  color:var(--text-3);
  font-size:13.5px;
  padding:12px 0;
}
.thinking-dots{display:flex;gap:4px}
.thinking-dots span{
  width:5px;height:5px;
  border-radius:50%;
  background:var(--text-3);
  animation:bounce .9s infinite ease-in-out;
}
.thinking-dots span:nth-child(2){animation-delay:.15s}
.thinking-dots span:nth-child(3){animation-delay:.3s}
@keyframes bounce{0%,60%,100%{transform:translateY(0)}30%{transform:translateY(-5px)}}

/* welcome screen */
#welcome{
  display:flex;
  flex-direction:column;
  align-items:center;
  justify-content:center;
  height:100%;
  text-align:center;
  padding:40px 24px;
  gap:28px;
}
.welcome-logo{
  width:56px;height:56px;
  background:linear-gradient(135deg,var(--accent),var(--accent-2));
  border-radius:16px;
  display:flex;align-items:center;justify-content:center;
  font-size:26px;
  box-shadow:0 0 40px var(--accent-glow);
}
.welcome-title{
  font-size:26px;
  font-weight:600;
  color:var(--text);
  letter-spacing:-.4px;
}
.welcome-sub{
  font-size:15px;
  color:var(--text-2);
  max-width:420px;
  line-height:1.6;
}
.starter-grid{
  display:grid;
  grid-template-columns:1fr 1fr;
  gap:10px;
  max-width:560px;
  width:100%;
}
.starter-btn{
  background:var(--surface);
  border:1px solid var(--border);
  border-radius:var(--radius);
  padding:14px 16px;
  text-align:left;
  cursor:pointer;
  transition:all .15s;
  color:var(--text);
  font-family:var(--font);
  font-size:13.5px;
  line-height:1.45;
}
.starter-btn:hover{
  background:var(--surface-2);
  border-color:var(--accent);
  box-shadow:0 0 0 1px var(--accent);
}
.starter-icon{font-size:18px;margin-bottom:6px;display:block}
.starter-title{font-weight:500;color:var(--text);display:block;margin-bottom:2px}
.starter-desc{font-size:12.5px;color:var(--text-3)}

/* ── input area ── */
#input-area{
  border-top:1px solid var(--border);
  background:var(--bg);
  padding:16px 24px 20px;
  flex-shrink:0;
}
.input-wrap{
  max-width:760px;
  margin:0 auto;
}
.input-box{
  background:var(--surface);
  border:1px solid var(--border);
  border-radius:var(--radius);
  transition:border-color .15s,box-shadow .15s;
  overflow:hidden;
}
.input-box:focus-within{
  border-color:var(--accent);
  box-shadow:0 0 0 3px var(--accent-glow);
}
#input{
  width:100%;
  padding:14px 16px 6px;
  background:transparent;
  border:none;
  outline:none;
  color:var(--text);
  font-family:var(--font);
  font-size:15px;
  line-height:1.55;
  resize:none;
  min-height:52px;
  max-height:200px;
}
#input::placeholder{color:var(--text-3)}
.input-footer{
  display:flex;align-items:center;justify-content:space-between;
  padding:6px 12px 10px;
}
.mode-pills{
  display:flex;gap:4px;
  flex-wrap:wrap;
}
.mode-pill{
  font-size:12px;
  font-weight:500;
  padding:3px 10px;
  border-radius:20px;
  border:1px solid var(--border);
  color:var(--text-3);
  cursor:pointer;
  transition:all .12s;
  background:none;
  font-family:var(--font);
}
.mode-pill:hover,.mode-pill.active{
  background:var(--surface-3);
  color:var(--text);
  border-color:var(--text-3);
}
#send-btn{
  width:34px;height:34px;
  background:var(--accent);
  border:none;
  border-radius:8px;
  color:#fff;
  cursor:pointer;
  display:flex;align-items:center;justify-content:center;
  transition:all .15s;
  flex-shrink:0;
}
#send-btn:hover{background:var(--accent-2);transform:translateY(-1px)}
#send-btn:active{transform:translateY(0)}
#send-btn:disabled{background:var(--surface-3);cursor:not-allowed;transform:none}
.input-hint{
  font-size:12px;
  color:var(--text-3);
  text-align:center;
  margin-top:10px;
}

/* ── scrollbar ── */
::-webkit-scrollbar{width:5px;height:5px}
::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:var(--surface-3);border-radius:3px}

/* ── responsive ── */
@media(max-width:720px){
  #sidebar{width:240px}
  #sidebar.hidden{transform:translateX(-240px)}
  #main{margin-left:0}
  #main.full{margin-left:0}
  .msg-wrap{padding:4px 16px}
  .starter-grid{grid-template-columns:1fr}
  .msg-media img,.msg-media video{max-width:100%}
}
</style>
</head>
<body>

<!-- sidebar -->
<aside id="sidebar">
  <div class="sidebar-header">
    <div class="logo">
      <div class="logo-icon">✦</div>
      Omni Agent
    </div>
  </div>
  <button class="new-chat-btn" onclick="newChat()">
    <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>
    New conversation
  </button>

  <div class="caps-section">
    <div class="caps-label">Capabilities</div>
    <div id="caps-list">
      <div class="cap-row"><div class="cap-dot off"></div><span>Loading…</span></div>
    </div>
  </div>

  <div class="modes-section">
    <div class="caps-label" style="margin-bottom:8px">Quick modes</div>
    <div class="mode-chip" onclick="insertSlash('/research ')"><span class="chip-icon">🔍</span> Research</div>
    <div class="mode-chip" onclick="insertSlash('/image ')"><span class="chip-icon">🎨</span> Image</div>
    <div class="mode-chip" onclick="insertSlash('/code ')"><span class="chip-icon">💻</span> Code</div>
    <div class="mode-chip" onclick="insertSlash('/video ')"><span class="chip-icon">🎬</span> Video</div>
  </div>
</aside>

<!-- main -->
<div id="main">
  <!-- topbar -->
  <div id="topbar">
    <button id="menu-btn" onclick="toggleSidebar()" title="Toggle sidebar">
      <svg width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h16"/></svg>
    </button>
    <div class="topbar-title">Omni Agent</div>
    <div class="model-badge" id="model-badge">Loading…</div>
  </div>

  <!-- messages -->
  <div id="msgs">
    <div id="welcome">
      <div class="welcome-logo">✦</div>
      <div>
        <div class="welcome-title">What can I help with?</div>
        <div class="welcome-sub" style="margin-top:8px">Research the web, generate images, write & run code, build websites, or just chat.</div>
      </div>
      <div class="starter-grid">
        <button class="starter-btn" onclick="sendStarter('/image a cyberpunk cityscape at night, neon rain')">
          <span class="starter-icon">🎨</span>
          <span class="starter-title">Generate an image</span>
          <span class="starter-desc">Cyberpunk city at night with neon rain</span>
        </button>
        <button class="starter-btn" onclick="sendStarter('/research What are the latest breakthroughs in quantum computing?')">
          <span class="starter-icon">🔍</span>
          <span class="starter-title">Research a topic</span>
          <span class="starter-desc">Latest quantum computing breakthroughs</span>
        </button>
        <button class="starter-btn" onclick="sendStarter('/code Write a Python web scraper with rate limiting and retry logic')">
          <span class="starter-icon">💻</span>
          <span class="starter-title">Write some code</span>
          <span class="starter-desc">Python web scraper with rate limiting</span>
        </button>
        <button class="starter-btn" onclick="sendStarter('Build me a modern portfolio website for a photographer')">
          <span class="starter-icon">🌐</span>
          <span class="starter-title">Create a website</span>
          <span class="starter-desc">Portfolio site for a photographer</span>
        </button>
      </div>
    </div>
  </div>

  <!-- input -->
  <div id="input-area">
    <div class="input-wrap">
      <div class="input-box">
        <textarea id="input" rows="1" placeholder="Message Omni Agent…  (use /image, /code, /research, /video)"></textarea>
        <div class="input-footer">
          <div class="mode-pills">
            <button class="mode-pill" onclick="insertSlash('/image ')" title="Generate an image">🎨 Image</button>
            <button class="mode-pill" onclick="insertSlash('/code ')" title="Write & run code">💻 Code</button>
            <button class="mode-pill" onclick="insertSlash('/research ')" title="Search the web">🔍 Research</button>
            <button class="mode-pill" onclick="insertSlash('/video ')" title="Generate a video">🎬 Video</button>
          </div>
          <button id="send-btn" onclick="sendMsg()" title="Send (Enter)">
            <svg width="15" height="15" fill="currentColor" viewBox="0 0 24 24"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/></svg>
          </button>
        </div>
      </div>
      <div class="input-hint">Enter to send · Shift+Enter for new line</div>
    </div>
  </div>
</div>

<script>
// ── state ──
let busy = false;
let sidebarOpen = true;

// ── sidebar ──
function toggleSidebar() {
  const sb = document.getElementById('sidebar');
  const main = document.getElementById('main');
  sidebarOpen = !sidebarOpen;
  sb.classList.toggle('hidden', !sidebarOpen);
  main.classList.toggle('full', !sidebarOpen);
}

// on mobile start hidden
if (window.innerWidth < 720) {
  sidebarOpen = false;
  document.getElementById('sidebar').classList.add('hidden');
  document.getElementById('main').classList.add('full');
}

// ── capabilities ──
async function loadCaps() {
  try {
    const r = await fetch('/api/caps');
    const data = await r.json();
    const list = document.getElementById('caps-list');
    const badge = document.getElementById('model-badge');
    list.innerHTML = '';
    let modelName = '';
    Object.entries(data).forEach(([name, [ok, msg]]) => {
      const row = document.createElement('div');
      row.className = 'cap-row';
      row.innerHTML = `<div class="cap-dot ${ok?'on':'off'}"></div>
        <div><span class="cap-name">${name}</span></div>`;
      row.title = msg;
      list.appendChild(row);
      if (name === 'chat/code' && ok) {
        // extract model name from msg
        const m = msg.match(/chat:([^\s|]+)/);
        modelName = m ? m[1] : 'LLM';
      }
    });
    if (modelName) badge.textContent = modelName;
    else badge.textContent = 'Groq / Ollama';
  } catch(e) {
    document.getElementById('caps-list').innerHTML =
      '<div class="cap-row"><div class="cap-dot off"></div><span>Could not load</span></div>';
  }
}
loadCaps();

// ── helpers ──
function insertSlash(cmd) {
  const inp = document.getElementById('input');
  inp.value = cmd;
  inp.focus();
  autoResize(inp);
}

function autoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 200) + 'px';
}

function newChat() {
  fetch('/api/reset', {method:'POST'}).catch(()=>{});
  document.getElementById('msgs').innerHTML = '';
  document.getElementById('msgs').appendChild(welcomeEl());
}

function welcomeEl() {
  // rebuild welcome
  const w = document.createElement('div');
  w.id = 'welcome';
  w.style.cssText = 'display:flex;flex-direction:column;align-items:center;justify-content:center;height:100%;text-align:center;padding:40px 24px;gap:28px';
  w.innerHTML = document.getElementById('welcome')?.innerHTML || '';
  return w;
}

// ── input behaviour ──
const inp = document.getElementById('input');
inp.addEventListener('input', () => autoResize(inp));
inp.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    if (!busy) sendMsg();
  }
});

// ── rendering ──
function escHtml(s) {
  return s.replace(/[&<>"']/g, c =>
    ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function renderText(raw) {
  // fenced code blocks
  let html = raw.replace(/```(\w*)\n?([\s\S]*?)```/g, (_, lang, code) => {
    const l = lang || 'code';
    const id = 'cb' + Math.random().toString(36).slice(2);
    return `<div class="code-block-wrap">
      <div class="code-block-header">
        <span class="code-block-lang">${escHtml(l)}</span>
        <button class="copy-code-btn" onclick="copyCode('${id}')">Copy</button>
      </div>
      <pre class="code-block-body" id="${id}">${escHtml(code.trim())}</pre>
    </div>`;
  });
  // inline code
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
  // bold
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  // paragraph breaks
  html = html.replace(/\n\n/g, '<br><br>');
  return html;
}

function copyCode(id) {
  const el = document.getElementById(id);
  if (!el) return;
  navigator.clipboard.writeText(el.textContent).then(() => {
    const btn = el.parentElement.querySelector('.copy-code-btn');
    if (btn) { btn.textContent = 'Copied!'; setTimeout(()=>btn.textContent='Copy', 2000); }
  });
}

function intentTag(intent) {
  if (!intent || intent === '…') return '';
  const labels = {image:'🎨 Image',video:'🎬 Video',code:'💻 Code',
    research:'🔍 Research',chat:'💬 Chat'};
  return `<span class="intent-tag ${intent}">${labels[intent] || intent}</span>`;
}

function addMessage(role, intent, textHtml, mediaFile) {
  // hide welcome
  const w = document.getElementById('welcome');
  if (w) w.remove();

  const msgs = document.getElementById('msgs');
  const wrap = document.createElement('div');
  wrap.className = 'msg-wrap';

  const isUser = role === 'user';
  const avatarContent = isUser ? 'U' : '✦';
  const avatarClass = isUser ? 'user' : 'bot';
  const name = isUser ? 'You' : 'Omni';

  let mediaHtml = '';
  if (mediaFile) {
    if (mediaFile.endsWith('.mp4')) {
      mediaHtml = `<div class="msg-media"><video src="/${mediaFile}" controls></video></div>`;
    } else if (mediaFile.endsWith('.html')) {
      mediaHtml = `<div class="msg-media site-preview">
        <div class="site-preview-bar">
          <div class="site-preview-dots"><span></span><span></span><span></span></div>
          <div class="site-preview-url">Generated website</div>
          <a class="site-preview-link" href="/${mediaFile}" target="_blank">Open ↗</a>
        </div>
        <iframe src="/${mediaFile}" sandbox="allow-scripts allow-same-origin"></iframe>
      </div>`;
    } else {
      mediaHtml = `<div class="msg-media"><img src="/${mediaFile}" alt="Generated image" loading="lazy"></div>`;
    }
  }

  wrap.innerHTML = `<div class="msg">
    <div class="msg-avatar ${avatarClass}">${avatarContent}</div>
    <div class="msg-body">
      <div class="msg-meta">${name} ${intentTag(intent)}</div>
      <div class="msg-text">${textHtml}</div>
      ${mediaHtml}
    </div>
  </div>`;

  msgs.appendChild(wrap);
  msgs.scrollTo({top: msgs.scrollHeight, behavior:'smooth'});
  return wrap;
}

function showThinking() {
  const msgs = document.getElementById('msgs');
  const wrap = document.createElement('div');
  wrap.className = 'msg-wrap';
  wrap.id = 'thinking';
  wrap.innerHTML = `<div class="msg">
    <div class="msg-avatar bot">✦</div>
    <div class="msg-body">
      <div class="msg-meta">Omni</div>
      <div class="thinking">
        <div class="thinking-dots"><span></span><span></span><span></span></div>
        <span>Thinking…</span>
      </div>
    </div>
  </div>`;
  msgs.appendChild(wrap);
  msgs.scrollTo({top: msgs.scrollHeight, behavior:'smooth'});
}

// ── send ──
async function sendMsg() {
  if (busy) return;
  const t = inp.value.trim();
  if (!t) return;

  inp.value = '';
  inp.style.height = 'auto';

  addMessage('user', null, escHtml(t), null);
  showThinking();
  busy = true;
  document.getElementById('send-btn').disabled = true;

  try {
    const r = await fetch('/api/chat', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({message: t})
    });
    const j = await r.json();
    const thinking = document.getElementById('thinking');
    if (thinking) thinking.remove();
    addMessage('bot', j.intent, renderText(j.text || ''), j.file);
  } catch(e) {
    const thinking = document.getElementById('thinking');
    if (thinking) thinking.remove();
    addMessage('bot', null, `<span style="color:var(--red)">Error: ${escHtml(String(e))}</span>`, null);
  } finally {
    busy = false;
    document.getElementById('send-btn').disabled = false;
    inp.focus();
  }
}

function sendStarter(text) {
  inp.value = text;
  autoResize(inp);
  sendMsg();
}
</script>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# HTTP server
# ---------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass  # quiet

    def _send(self, code: int, body, ctype: str = "text/html; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            return self._send(200, PAGE)
        if path == "/api/caps":
            caps = {k: list(v) for k, v in AGENT.capabilities().items()}
            return self._send(200, json.dumps(caps), "application/json")
        if path.startswith("/outputs/"):
            f = Path(path.lstrip("/"))
            if f.exists() and f.is_file():
                ctype, _ = mimetypes.guess_type(str(f))
                return self._send(200, f.read_bytes(), ctype or "application/octet-stream")
        self._send(404, "not found", "text/plain")

    def do_POST(self):
        parsed = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b"{}"

        if parsed == "/api/chat":
            payload = json.loads(body or b"{}")
            resp = AGENT.handle(payload.get("message", ""))
            out = {"intent": resp.intent.value, "text": resp.text, "file": resp.file_path}
            return self._send(200, json.dumps(out), "application/json")

        if parsed == "/api/reset":
            AGENT.history.clear()
            AGENT.in_website_mode = False
            return self._send(200, '{"ok":true}', "application/json")

        self._send(404, "{}", "application/json")


def main():
    srv = ThreadingHTTPServer(("0.0.0.0", 8000), Handler)
    print("\n  ✦ Omni Agent  →  http://localhost:8000\n")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")


if __name__ == "__main__":
    main()
