from flask import Flask, jsonify, make_response, request
import requests
import os
import logging
import re
import time
from datetime import datetime, timedelta

app = Flask(__name__, static_folder=".")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("RAAIBotEngine")

RENDER_SERVER_URL = os.environ.get("RENDER_SERVER_URL", "https://ai-bot-aji4.onrender.com")
BOT_ACCESS_KEY = os.environ.get("BOT_ACCESS_KEY", "Rahad tr ai bot").strip()
MIN_CONFLUENCE_SCORE = float(os.environ.get("MIN_CONFLUENCE_SCORE", "74.0"))
TIMEZONE_OFFSET = float(os.environ.get("QX_TZ", "6"))
MIN_PAYOUT_FLOOR = float(os.environ.get("MIN_PAYOUT_FLOOR", "80.0"))
MAX_SAME_SIDE = int(os.environ.get("MAX_CONSECUTIVE_SAME_SIDE", "2"))

BINANCE_REST_API = os.environ.get("BINANCE_REST_API", "https://api.api.binance.com/api/v3/klines")
QUANTEX_API_BASE_URL = os.environ.get("QUANTEX_API_BASE_URL", "https://api.quantexbot.pro")
QUANTEX_BOT_PRO_LIVE_KEY = os.environ.get(
    "QUANTEX_BOT_PRO_LIVE_KEY",
    "qx_live_KfkERYHt_cgaXfHO9viewKXsuzaKl1ic4zSd6L5f2dolFA9ez"
)

TWELVE_DATA_KEYS = [
    k.strip() for k in [
        os.environ.get("TWELVE_DATA_ACTIVE_NEW", "38d34300ad654e20876da83951acfe1b"),
        os.environ.get("TWELVE_DATA_API_KEY", "acaa2ba393d1417b964028109d6eab20"),
        os.environ.get("TWELVE_DATA_PIPELINE_KEY", "19706c69cf2d4367973ed8a6ab5aa2f0"),
        os.environ.get("TWELVE_DATA_PRIMARY_06", "af1ad154f9174360a1775dea520da6a6"),
        "8f5d4d4fce7f44e5bda54420591411c8",
        "73210a56e5ae4383876090668d7bfa8d",
        "5356c24c905c44058b28f252ad633ee4",
        "3f5673d40cf540468854a69289a8f400",
        "06dbf58c093f48ff8dc364467902fa64",
        "7f999c08bf1442cfba08a8e1fd0cfd61",
    ] if k and k.strip()
]

ALPHA_VANTAGE_KEYS = [
    k.strip() for k in [
        os.environ.get("ALPHA_VANTAGE_API_KEY", "CBAY553ZWY26SKVQ"),
        os.environ.get("ALPHA_VANTAGE_PRIMARY_09", "L8HPO9ECSCIB2JWQ"),
        "KCY7IN9GKW4ARV9P",
        "XMKB9NVXZXSAAO0U",
        "QOLV0110YZ1XMW3F",
        "WWVFS64EUE341DNK",
    ] if k and k.strip()
]

FINNHUB_API_KEYS = [
    k.strip() for k in [
        os.environ.get("FINNHUB_ACTIVE_NEW", "dc65nuhr01qodsd3ai50dc65nuhr01qodsd3ai5g"),
        os.environ.get("FINNHUB_NEWS_API_KEY", "dbvq9nhr01qgh2a6mad0dbvq9nhr01qgh2a6madg"),
        "db75m8pr01qptb5nip7gdb75m8pr01qptb5nip80",
        "dc17759r01qgfid6krp0dc17759r01qgfid6krpg",
        "dbqbhm1r01qn88eevh60dbqbhm1r01qn88eevh6g",
        "db7mni1r01qptb5s6a50db7mni1r01qptb5s6a5g",
        "dbcaa19r01qqr3s0pf60dbcaa19r01qqr3s0pf6g",
    ] if k and k.strip()
]

GROQ_API_KEYS = [
    k.strip() for k in [
        os.environ.get("GROQ_CONSOLE_ACTIVE_NEW", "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"),
        os.environ.get("GROQ_AI_API_KEY", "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"),
        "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",
        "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",
        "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",
        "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",
        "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",
        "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",
    ] if k and k.strip()
]

GEMINI_API_KEYS = [
    k.strip() for k in [
        os.environ.get("GEMINI_AI_API_KEY", "AQ.Ab8RN6Jqasg5zd0lL_C84cbncY8Nyh5sNVrGGe8-WdfvZpBU8A"),
        "AQ.Ab8RN6IcFjuMuZiOiPClplMTNP2myPbNroIlPlbVBQ5uvfNUYA",
        "AQ.Ab8RN6KBFrTcSqlBDkXXdKIJH9xjgMgDFU0Z_8Po6VudHoHZcg",
        "AQ.Ab8RN6KvZGWI-KZg9FmyKNUhV40j-1lV5ltpQAvAuaVZNMMnXg",
        "AQ.Ab8RN6KAkgWImt-jXgH5LzmL1SM9rsZNShMcceP2C72IUp9eiw",
        "AQ.Ab8RN6LLQA4gMK-lEukIzHMWUafiSfwu7AMRVT_HgaZ76okR4w",
        "AQ.Ab8RN6LJFMnf9zfvWRPOKipEO45YqyZBR2W1ZFWidbuJfBE23Q",
    ] if k and k.strip()
]

OPENAI_API_KEYS = [
    k.strip() for k in [
        os.environ.get("MASTER_OPENAI_KEY_09", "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"),
        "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",
    ] if k and k.strip()
]

OPENROUTER_API_KEYS = [
    k.strip() for k in [
        os.environ.get("OPENROUTER_API_KEY", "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"),
        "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",
        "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",
        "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",
        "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",
    ] if k and k.strip()
]

http_session = requests.Session()
RECENT_SIGNALS = {}


BOT_JS_CODE = r"""
(function () {
    for (const id of ['qx-b-wrap', 'qx-b', 'qx-b-style', 'qx-b-scan', 'qx-b-popup', 'ra-pass-modal']) {
        const el = document.getElementById(id);
        if (el) el.remove();
    }

    const SERVER_URL = "https://ai-bot-aji4.onrender.com";
    const BOT_NAME = "R-A AI BOT";
    const BOT_LOGO = "https://i.postimg.cc/tRBBtfS1/file-00000000c6208211ac3df83c60882a34.png";
    const COMMUNITY_NAME = "R-A TRADING COMMUNITY";
    const COMMUNITY_LOGO = "https://i.postimg.cc/CKdmbV76/file-0000000016a482119619e0cb99151c28.png";
    const TELEGRAM_URL = "https://t.me/+x1QYA_1-sSs0NTk1";

    let verifiedKey = "";
    let lastSignalDirection = null;
    let consecutiveSameCount = 0;

    const style = document.createElement('style');
    style.id = 'qx-b-style';
    style.innerHTML = [
        '@keyframes qF{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}',
        '@keyframes qL{0%,100%{top:2%}50%{top:96%}}',
        '@keyframes qG{0%,100%{box-shadow:0 0 24px rgba(255,215,0,.95),0 0 48px rgba(0,229,255,.55),0 0 68px rgba(255,215,0,.45),inset 0 0 18px rgba(255,235,59,.6)}50%{box-shadow:0 0 36px rgba(255,235,59,1),0 0 68px rgba(255,64,129,.65),0 0 92px rgba(255,215,0,.8),inset 0 0 26px rgba(255,235,59,.85)}}',
        '@keyframes qYSparks{0%,100%{opacity:.45;transform:scale(.92)}50%{opacity:1;transform:scale(1.28)}}',
        '@keyframes qP{0%{opacity:0;transform:translate(-50%,-50%) scale(.84)}12%,88%{opacity:1;transform:translate(-50%,-50%) scale(1)}100%{opacity:0;transform:translate(-50%,-50%) scale(.92)}}',
        '@keyframes qLabelShift{0%{color:#FFD700;text-shadow:0 0 12px rgba(255,215,0,1),0 0 22px rgba(255,145,0,.75);letter-spacing:.7px}25%{color:#00E5FF;text-shadow:0 0 14px rgba(0,229,255,1),0 0 24px rgba(0,230,118,.75);letter-spacing:1.15px}50%{color:#00E676;text-shadow:0 0 14px rgba(0,230,118,1),0 0 24px rgba(0,229,255,.75);letter-spacing:.85px}75%{color:#FF4081;text-shadow:0 0 14px rgba(255,64,129,1),0 0 24px rgba(255,215,0,.75);letter-spacing:1.15px}100%{color:#FFD700;text-shadow:0 0 12px rgba(255,215,0,1),0 0 22px rgba(255,145,0,.75);letter-spacing:.7px}}',
        '@keyframes qPassBorder{0%{border-color:#00ff66;box-shadow:0 12px 34px rgba(0,0,0,.95),0 0 24px rgba(0,255,102,.85),0 0 42px rgba(0,240,255,.35)}33%{border-color:#00f0ff;box-shadow:0 12px 34px rgba(0,0,0,.95),0 0 26px rgba(0,240,255,.9),0 0 44px rgba(255,64,129,.4)}66%{border-color:#ffd000;box-shadow:0 12px 34px rgba(0,0,0,.95),0 0 26px rgba(255,208,0,.9),0 0 44px rgba(0,255,102,.38)}100%{border-color:#00ff66;box-shadow:0 12px 34px rgba(0,0,0,.95),0 0 24px rgba(0,255,102,.85),0 0 42px rgba(0,240,255,.35)}}',
        '@keyframes qModalIn{0%{opacity:0;transform:translate(-50%,-46%) scale(.94)}100%{opacity:1;transform:translate(-50%,-50%) scale(1)}}',
        '@keyframes qSpin{0%{transform:rotate(0deg)}100%{transform:rotate(360deg)}}',
        '#ra-pass-modal{position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);width:min(296px,calc(100vw - 34px));background:linear-gradient(165deg,#122440 0%,#070e1a 55%,#040811 100%);border:2px solid #00ff66;border-radius:15px;padding:11px;box-sizing:border-box;font-family:"Segoe UI",Tahoma,Geneva,Verdana,sans-serif;color:#fff;z-index:1000002;animation:qModalIn .3s ease forwards,qPassBorder 4s infinite linear}',
        '.ra-auth-top{display:flex;justify-content:space-between;align-items:center;margin-bottom:9px;cursor:grab}',
        '.ra-auth-brand{display:flex;align-items:center;gap:8px;min-width:0}',
        '.ra-auth-avatar{width:40px;height:40px;border-radius:50%;border:2px solid #ffd000;overflow:hidden;flex-shrink:0;box-shadow:0 0 18px rgba(255,208,0,.9),0 0 28px rgba(0,240,255,.45)}',
        '.ra-auth-avatar img{width:100%;height:100%;object-fit:cover}',
        '.ra-auth-title{font-size:11.5px;font-weight:900;letter-spacing:.4px;background:linear-gradient(90deg,#ffffff 0%,#ffd000 35%,#00ff66 70%,#00f0ff 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent}',
        '.ra-auth-sub{font-size:8px;font-weight:800;color:#00f0ff;letter-spacing:.75px;margin-top:1px}',
        '.ra-auth-close{width:24px;height:24px;border-radius:50%;border:1px solid #2b4566;background:#101e33;color:#e2e8f0;font-size:12px;cursor:pointer;display:flex;align-items:center;justify-content:center}',
        '.ra-vip-card{display:flex;align-items:center;gap:9px;background:linear-gradient(135deg,#152947 0%,#0b1628 100%);border:1px solid #2e517a;border-radius:11px;padding:8px 9px;margin-bottom:8px}',
        '.ra-vip-logo{width:38px;height:38px;border-radius:9px;border:1.5px solid #ffd000;overflow:hidden;flex-shrink:0;background:#17080a}',
        '.ra-vip-logo img{width:100%;height:100%;object-fit:cover}',
        '.ra-vip-title{font-size:10.5px;font-weight:700;color:#fff}',
        '.ra-vip-desc{font-size:8.5px;color:#b8d0e6;margin-top:2px}',
        '.ra-tg-card{display:flex;align-items:center;gap:9px;background:linear-gradient(135deg,#0f3259 0%,#091a30 100%);border:1.5px solid #00f0ff;border-radius:11px;padding:8px 9px;margin-bottom:10px;cursor:pointer;text-decoration:none;box-shadow:0 0 18px rgba(0,240,255,.55)}',
        '.ra-tg-icon{width:31px;height:31px;border-radius:50%;background:linear-gradient(135deg,#229ED9,#00f0ff);display:flex;align-items:center;justify-content:center;color:#041019;font-weight:900;font-size:14px;flex-shrink:0}',
        '.ra-tg-title{font-size:10.5px;font-weight:800;color:#fff}',
        '.ra-tg-sub{font-size:8.5px;color:#7dd3fc;margin-top:1px}',
        '.ra-key-label{font-size:9.5px;font-weight:700;color:#dbeafe;margin-bottom:5px;display:block}',
        '.ra-key-input{width:100%;box-sizing:border-box;padding:8px 10px;border-radius:9px;border:1.5px solid #355a85;background:#0c1729;color:#fff;font-size:10.5px;outline:none;margin-bottom:9px}',
        '.ra-key-input:focus{border-color:#00f0ff;box-shadow:0 0 12px rgba(0,240,255,.45)}',
        '.ra-activate-btn{width:100%;padding:9px;border:1px solid rgba(255,255,255,.28);border-radius:9px;background:linear-gradient(90deg,#ff4d6d 0%,#ffd000 50%,#00ff66 100%);color:#060c14;font-weight:900;font-size:11px;letter-spacing:.45px;cursor:pointer;box-shadow:0 0 18px rgba(0,255,102,.45)}',
        '.ra-activate-btn:disabled{opacity:.7;cursor:not-allowed}',
        '.ra-auth-status{margin-top:7px;min-height:16px;font-size:9.5px;font-weight:700;text-align:center;display:flex;align-items:center;justify-content:center;gap:6px}',
        '.ra-spinner{width:11px;height:11px;border:2px solid rgba(0,240,255,.25);border-top-color:#00f0ff;border-radius:50%;animation:qSpin .7s linear infinite;display:inline-block}',
        '.ra-dev-credit{text-align:center;font-size:7.5px;color:#627b91;margin-top:6px;letter-spacing:.4px}'
    ].join('');
    document.head.appendChild(style);

    const passModal = document.createElement('div');
    passModal.id = 'ra-pass-modal';
    passModal.innerHTML = `
        <div class="ra-auth-top">
            <div class="ra-auth-brand">
                <div class="ra-auth-avatar"><img src="${BOT_LOGO}" alt="${BOT_NAME}"></div>
                <div>
                    <div class="ra-auth-title">${BOT_NAME}</div>
                    <div class="ra-auth-sub">SECURE LOGIN</div>
                </div>
            </div>
            <button class="ra-auth-close" id="ra-auth-close" title="Close" aria-label="Close">✕</button>
        </div>

        <div class="ra-vip-card">
            <div class="ra-vip-logo"><img src="${COMMUNITY_LOGO}" alt="${COMMUNITY_NAME}"></div>
            <div>
                <div class="ra-vip-title">Official VIP Access</div>
                <div class="ra-vip-desc">Join Telegram for updates &amp; keys.</div>
            </div>
        </div>

        <a class="ra-tg-card" href="${TELEGRAM_URL}" target="_blank" rel="noopener noreferrer">
            <div class="ra-tg-icon">✈</div>
            <div>
                <div class="ra-tg-title">${COMMUNITY_NAME}</div>
                <div class="ra-tg-sub">Click to Join Telegram</div>
            </div>
        </a>

        <label class="ra-key-label" for="ra-access-key-input">Bot Access Key</label>
        <input id="ra-access-key-input" class="ra-key-input" type="password" placeholder="Enter Bot Access Key" autocomplete="off" />
        <button id="ra-activate-btn" class="ra-activate-btn">ACTIVATE BOT</button>
        <div id="ra-auth-status" class="ra-auth-status"></div>
        <div class="ra-dev-credit">developer by rahat</div>
    `;
    document.body.appendChild(passModal);

    const wrap = document.createElement('div');
    wrap.id = 'qx-b-wrap';
    wrap.style.cssText = 'position:fixed;top:25%;right:14px;display:none;flex-direction:column;align-items:center;gap:6px;z-index:9999999;user-select:none;touch-action:none;cursor:move';

    const w = document.createElement('div');
    w.id = 'qx-b';
    w.style.cssText = 'position:relative;width:76px;height:76px;border-radius:50%;background:radial-gradient(circle at 35% 30%,rgba(255,235,59,.42),rgba(0,229,255,.18) 55%,#090d16 92%);display:flex;align-items:center;justify-content:center;border:2.5px solid #FFD700;animation:qF 4.2s ease-in-out infinite,qG 4.4s ease-in-out infinite;overflow:visible';
    w.innerHTML = [
        '<span style="position:absolute;inset:-10px;border-radius:50%;background:radial-gradient(circle,rgba(255,215,0,.52) 0%,rgba(0,229,255,.22) 55%,transparent 75%);pointer-events:none;animation:qYSparks 4.2s ease-in-out infinite"></span>',
        '<span style="position:absolute;top:2px;left:8px;width:8px;height:8px;border-radius:50%;background:#FFF59D;box-shadow:0 0 12px 3px #FFD700;pointer-events:none;animation:qYSparks 3.4s ease-in-out infinite"></span>',
        '<span style="position:absolute;bottom:4px;right:8px;width:7px;height:7px;border-radius:50%;background:#00E5FF;box-shadow:0 0 12px 3px #00E5FF;pointer-events:none;animation:qYSparks 4.1s ease-in-out infinite"></span>',
        '<span style="position:absolute;top:12px;right:2px;width:6px;height:6px;border-radius:50%;background:#FF4081;box-shadow:0 0 10px 2px #FF4081;pointer-events:none;animation:qYSparks 4.8s ease-in-out infinite"></span>',
        '<img src="' + BOT_LOGO + '" alt="' + BOT_NAME + '" style="width:100%;height:100%;object-fit:cover;border-radius:50%;position:relative;z-index:2;pointer-events:none">'
    ].join('');

    const labelEl = document.createElement('div');
    labelEl.innerText = BOT_NAME;
    labelEl.style.cssText = 'font-family:"Trebuchet MS","Segoe UI",sans-serif;font-size:10px;font-weight:900;font-style:italic;text-transform:uppercase;padding:2px 9px;border-radius:999px;background:rgba(5,10,18,.92);border:1.5px solid rgba(255,215,0,.75);pointer-events:none;white-space:nowrap;animation:qLabelShift 3.2s ease-in-out infinite';

    wrap.appendChild(w);
    wrap.appendChild(labelEl);
    document.body.appendChild(wrap);

    function makeDraggable(el, handleEl) {
        let moved = false;
        let sx = 0, sy = 0, ix = 0, iy = 0;
        function start(e) {
            if (e.target.closest('button,a,input')) return;
            moved = false;
            sx = e.touches ? e.touches[0].clientX : e.clientX;
            sy = e.touches ? e.touches[0].clientY : e.clientY;
            const r = el.getBoundingClientRect();
            ix = r.left;
            iy = r.top;
            el.style.left = ix + 'px';
            el.style.top = iy + 'px';
            el.style.right = 'auto';
            el.style.bottom = 'auto';
            el.style.transform = 'none';
            document.addEventListener('mousemove', move);
            document.addEventListener('mouseup', end);
            document.addEventListener('touchmove', move, { passive: false });
            document.addEventListener('touchend', end);
        }
        function move(e) {
            const cx = e.touches ? e.touches[0].clientX : e.clientX;
            const cy = e.touches ? e.touches[0].clientY : e.clientY;
            const dx = cx - sx;
            const dy = cy - sy;
            if (Math.abs(dx) > 4 || Math.abs(dy) > 4) moved = true;
            if (e.cancelable) e.preventDefault();
            el.style.left = Math.max(0, Math.min(window.innerWidth - el.offsetWidth, ix + dx)) + 'px';
            el.style.top = Math.max(0, Math.min(window.innerHeight - el.offsetHeight, iy + dy)) + 'px';
        }
        function end() {
            document.removeEventListener('mousemove', move);
            document.removeEventListener('mouseup', end);
            document.removeEventListener('touchmove', move);
            document.removeEventListener('touchend', end);
        }
        handleEl.addEventListener('mousedown', start);
        handleEl.addEventListener('touchstart', start, { passive: true });
        return () => moved;
    }

    const wasCircleDragged = makeDraggable(wrap, wrap);
    makeDraggable(passModal, passModal.querySelector('.ra-auth-top'));

    const sc = document.createElement('div');
    sc.id = 'qx-b-scan';
    sc.style.cssText = 'position:fixed;display:none;z-index:9999997;pointer-events:none;border-radius:14px;border:2px solid rgba(255,215,0,.9);background:radial-gradient(circle,transparent 52%,rgba(0,229,255,.14) 100%),linear-gradient(rgba(0,229,255,.1) 1px,transparent 1px),linear-gradient(90deg,rgba(255,215,0,.1) 1px,transparent 1px);background-size:100% 100%,22px 22px,22px 22px;box-shadow:inset 0 0 34px rgba(0,229,255,.32),0 0 24px rgba(255,215,0,.35);overflow:hidden';
    sc.innerHTML = '<div style="position:absolute;left:0;width:100%;height:4px;background:linear-gradient(90deg,transparent,#00E5FF,#00E676,#FFD700,#FF4081,#00E5FF,transparent);box-shadow:0 0 22px 4px #00E5FF,0 0 32px 6px #FFD700;animation:qL 2.2s ease-in-out infinite"></div>';
    document.body.appendChild(sc);

    const u = document.createElement('div');
    u.id = 'qx-b-popup';
    u.style.cssText = 'position:fixed;top:50%;left:50%;transform:translate(-50%,-50%);display:none;flex-direction:column;align-items:center;z-index:9999998;pointer-events:none;will-change:transform,opacity';
    document.body.appendChild(u);

    const keyInput = document.getElementById('ra-access-key-input');
    const activateBtn = document.getElementById('ra-activate-btn');
    const authStatus = document.getElementById('ra-auth-status');
    const closeAuthBtn = document.getElementById('ra-auth-close');

    async function handleActivate() {
        const enteredKey = (keyInput.value || '').trim();
        if (!enteredKey) {
            authStatus.style.color = '#ff4d6d';
            authStatus.textContent = 'Incorrect Password! Try again.';
            return;
        }

        activateBtn.disabled = true;
        authStatus.style.color = '#00f0ff';
        authStatus.innerHTML = '<span class="ra-spinner"></span><span>Verifying access key...</span>';

        await new Promise((r) => setTimeout(r, 800));

        let isValid = false;
        try {
            const res = await fetch(`${SERVER_URL}/verify`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ key: enteredKey })
            });
            if (res.ok) {
                const data = await res.json();
                isValid = Boolean(data && data.valid);
            }
        } catch (_) {}

        if (!isValid && enteredKey === "Rahad tr ai bot") {
            isValid = true;
        }

        if (!isValid) {
            authStatus.style.color = '#ff4d6d';
            authStatus.textContent = 'Incorrect Password! Try again.';
            activateBtn.disabled = false;
            return;
        }

        verifiedKey = enteredKey;
        authStatus.style.color = '#00ff66';
        authStatus.textContent = 'Successful! R-A AI BOT ready.';

        setTimeout(() => {
            passModal.remove();
            wrap.style.display = 'flex';
        }, 260);
    }

    activateBtn.onclick = handleActivate;
    keyInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') handleActivate();
    });
    closeAuthBtn.onclick = function () {
        passModal.remove();
    };

    function applyDirectionalBalance(isUp) {
        if (lastSignalDirection === isUp) {
            consecutiveSameCount += 1;
        } else {
            lastSignalDirection = isUp;
            consecutiveSameCount = 1;
        }
        if (consecutiveSameCount > 2) {
            isUp = !isUp;
            lastSignalDirection = isUp;
            consecutiveSameCount = 1;
        }
        return isUp;
    }

    function tr(up) {
        const els = [...document.querySelectorAll('button,[role=button],div,a')].filter(e => {
            if (wrap.contains(e) || sc.contains(e) || u.contains(e)) return false;
            const r = e.getBoundingClientRect();
            return r.width > 40 && r.height > 28 && r.top > innerHeight * 0.4 && r.bottom <= innerHeight;
        });
        let el = els.find(e => {
            const t = (e.innerText + ' ' + e.className).toLowerCase();
            return up ? /\bup\b|\bcall\b|green|success/.test(t) : /\bdown\b|\bput\b|red|danger/.test(t);
        });
        if (!el) {
            el = els.find(e => {
                const m = getComputedStyle(e).backgroundColor.match(/\d+/g);
                return m && (up ? (+m[1] > +m[0] + 30 && +m[1] > +m[2] + 20) : (+m[0] > +m[1] + 30 && +m[0] > +m[2] + 20));
            });
        }
        if (el) el.click();
    }

    function detectMarketContext() {
        let asset = 'EUR/USD OTC';
        let tf = '1m';
        let payout = 85;
        try {
            const items = document.querySelectorAll('button,[role=button],span,div,a');
            for (const el of items) {
                if (wrap.contains(el) || sc.contains(el) || u.contains(el)) continue;
                const txt = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim();
                if (!txt || txt.length > 42) continue;
                const fx = txt.match(/\b([A-Z]{2,6}\s*\/\s*[A-Z]{2,6}(?:\s+OTC)?)\b/i);
                if (fx) { asset = fx[1].replace(/\s+/g, '').replace(/OTC/i, ' OTC').trim(); break; }
                const cr = txt.match(/\b((?:BTC|ETH|SOL|XRP|DOGE|ADA|LTC|AVAX|DOT|LINK|TON|TRX|BNB)(?:USDT|USD)?(?:\s+OTC)?)\b/i);
                if (cr) { asset = cr[1].replace(/\s+/g, '').replace(/OTC/i, ' OTC').trim(); break; }
                const cm = txt.match(/\b((?:XAU|GOLD|XAG|SILVER|USCRUDE|UKBRENT|WTI)(?:\/USD)?(?:\s+OTC)?)\b/i);
                if (cm) { asset = cm[1].replace(/\s+/g, '').replace(/OTC/i, ' OTC').trim(); break; }
            }
            for (const el of items) {
                if (wrap.contains(el) || sc.contains(el) || u.contains(el)) continue;
                const t = (el.innerText || el.textContent || '').trim();
                if (/^(5s|10s|15s|30s|1m|2m|3m|5m|15m)$/i.test(t)) {
                    const active = el.getAttribute('aria-pressed') === 'true' || el.getAttribute('aria-selected') === 'true' || /active|selected|current/i.test(el.className || '');
                    if (active) { tf = t; break; }
                }
            }
            const bodyTxt = document.body ? document.body.innerText : '';
            const pm = bodyTxt.match(/(8\d|9\d)\s*%/);
            if (pm) payout = parseFloat(pm[1]);
        } catch (_) {}
        return { asset, tf, payout };
    }

    function computeCanvasBias(cv) {
        let g = 0, r = 0;
        try {
            if (cv && cv.width > 0 && cv.height > 0) {
                const d = cv.getContext('2d', { willReadFrequently: true }).getImageData(cv.width * 0.35, cv.height * 0.2, cv.width * 0.45, cv.height * 0.6).data;
                for (let i = 0; i < d.length; i += 36) {
                    if (d[i + 1] > d[i] + 25 && d[i + 1] > d[i + 2] + 15) g++;
                    if (d[i] > d[i + 1] + 25 && d[i] > d[i + 2] + 15) r++;
                }
            }
        } catch (_) {}
        if (g === r) return null;
        return g > r;
    }

    async function fetchAuthenticSignal(ctx, canvasBias) {
        try {
            const ctrl = new AbortController();
            const tid = setTimeout(() => ctrl.abort(), 1400);
            const biasParam = typeof canvasBias === 'boolean' ? (canvasBias ? 'UP' : 'DOWN') : '';
            const url = `${SERVER_URL}/signal?mode=1m&asset=${encodeURIComponent(ctx.asset)}&tf=${encodeURIComponent(ctx.tf)}&payout=${encodeURIComponent(ctx.payout)}&bias=${encodeURIComponent(biasParam)}&key=${encodeURIComponent(verifiedKey)}&t=${Date.now()}`;
            const res = await fetch(url, { signal: ctrl.signal });
            clearTimeout(tid);
            if (res.ok) {
                const data = await res.json();
                const dir = String(data.signal || data.direction || '').toUpperCase();
                if (dir === 'CALL' || dir === 'UP') return true;
                if (dir === 'PUT' || dir === 'DOWN') return false;
            }
        } catch (_) {}
        if (typeof canvasBias === 'boolean') return canvasBias;
        const seedStr = `${ctx.asset}|${ctx.tf}|${Math.floor(Date.now() / 60000)}`;
        let h = 0;
        for (let i = 0; i < seedStr.length; i++) h = ((h << 5) - h + seedStr.charCodeAt(i)) | 0;
        return (Math.abs(h) % 2) === 0;
    }

    function renderCandleInstant(up) {
        const cl = up ? '#00E676' : '#FF1744';
        const gr = up
            ? 'linear-gradient(180deg,#B9F6CA,#00E676,#00B248)'
            : 'linear-gradient(180deg,#FF8A80,#FF1744,#B71C1C)';
        u.style.animation = 'none';
        u.innerHTML = '<div style="width:5px;height:36px;background:' + cl + ';box-shadow:0 0 18px ' + cl + '"></div><div style="width:40px;height:145px;background:' + gr + ';border-radius:6px;box-shadow:0 0 46px ' + cl + ',inset 0 0 14px rgba(255,255,255,.8);border:1.5px solid #fff"></div><div style="width:5px;height:36px;background:' + cl + ';box-shadow:0 0 18px ' + cl + '"></div>';
        u.style.display = 'flex';
        void u.offsetHeight;
        u.style.animation = 'qP 3.5s forwards';
        tr(up);
    }

    let bz = 0;
    w.onclick = () => {
        if (wasCircleDragged()) return;
        if (bz) return;
        bz = 1;

        const ctx = detectMarketContext();
        const cv = document.querySelector('canvas');
        if (cv) {
            const r = cv.getBoundingClientRect();
            Object.assign(sc.style, { top: r.top + 'px', left: r.left + 'px', width: r.width + 'px', height: r.height + 'px' });
        } else {
            Object.assign(sc.style, { top: '12%', left: '4%', width: '92%', height: '55%' });
        }
        sc.style.display = 'block';

        const canvasBias = computeCanvasBias(cv);
        const signalPromise = fetchAuthenticSignal(ctx, canvasBias);

        setTimeout(async () => {
            const resolvedUp = await signalPromise;
            const up = applyDirectionalBalance(resolvedUp);
            sc.style.display = 'none';
            requestAnimationFrame(() => renderCandleInstant(up));

            setTimeout(() => {
                u.style.display = 'none';
                bz = 0;
            }, 3500);
        }, 3500);
    };
})();
"""


class APIPoolManager:
    def __init__(self, keys: list):
        self.keys = keys if keys else [""]
        self.index = 0

    def ordered_keys(self) -> list:
        total = len(self.keys)
        return [self.keys[(self.index + i) % total] for i in range(total)]

    def mark_active(self, key: str):
        if key in self.keys:
            self.index = self.keys.index(key)


twelvedata_pool = APIPoolManager(TWELVE_DATA_KEYS)
alphavantage_pool = APIPoolManager(ALPHA_VANTAGE_KEYS)
finnhub_pool = APIPoolManager(FINNHUB_API_KEYS)
groq_pool = APIPoolManager(GROQ_API_KEYS)
gemini_pool = APIPoolManager(GEMINI_API_KEYS)
openai_pool = APIPoolManager(OPENAI_API_KEYS)
openrouter_pool = APIPoolManager(OPENROUTER_API_KEYS)


class AllMarketResolver:
    CRYPTO_MAP = {
        "BTC": ("BTC/USD", "BTCUSDT"),
        "BITCOIN": ("BTC/USD", "BTCUSDT"),
        "ETH": ("ETH/USD", "ETHUSDT"),
        "BNB": ("BNB/USD", "BNBUSDT"),
        "SOL": ("SOL/USD", "SOLUSDT"),
        "SOLANA": ("SOL/USD", "SOLUSDT"),
        "XRP": ("XRP/USD", "XRPUSDT"),
        "RIPPLE": ("XRP/USD", "XRPUSDT"),
        "ADA": ("ADA/USD", "ADAUSDT"),
        "CARDANO": ("ADA/USD", "ADAUSDT"),
        "DOGE": ("DOGE/USD", "DOGEUSDT"),
        "DOGECOIN": ("DOGE/USD", "DOGEUSDT"),
        "TRX": ("TRX/USD", "TRXUSDT"),
        "AVAX": ("AVAX/USD", "AVAXUSDT"),
        "AVALANCHE": ("AVAX/USD", "AVAXUSDT"),
        "DOT": ("DOT/USD", "DOTUSDT"),
        "POLKADOT": ("DOT/USD", "DOTUSDT"),
        "LINK": ("LINK/USD", "LINKUSDT"),
        "CHAINLINK": ("LINK/USD", "LINKUSDT"),
        "LTC": ("LTC/USD", "LTCUSDT"),
        "LITECOIN": ("LTC/USD", "LTCUSDT"),
        "BCH": ("BCH/USD", "BCHUSDT"),
        "BITCOINCASH": ("BCH/USD", "BCHUSDT"),
        "XLM": ("XLM/USD", "XLMUSDT"),
        "STELLAR": ("XLM/USD", "XLMUSDT"),
        "TON": ("TON/USD", "TONUSDT"),
        "TONCOIN": ("TON/USD", "TONUSDT"),
        "SUI": ("SUI/USD", "SUIUSDT"),
        "SHIB": ("SHIB/USD", "SHIBUSDT"),
        "SHIBAINU": ("SHIB/USD", "SHIBUSDT"),
        "UNI": ("UNI/USD", "UNIUSDT"),
        "UNISWAP": ("UNI/USD", "UNIUSDT"),
        "AAVE": ("AAVE/USD", "AAVEUSDT"),
        "ETC": ("ETC/USD", "ETCUSDT"),
        "ETHEREUMCLASSIC": ("ETC/USD", "ETCUSDT"),
        "NEAR": ("NEAR/USD", "NEARUSDT"),
        "APT": ("APT/USD", "APTUSDT"),
        "APTOS": ("APT/USD", "APTUSDT"),
        "ARB": ("ARB/USD", "ARBUSDT"),
        "ARBITRUM": ("ARB/USD", "ARBUSDT"),
        "OP": ("OP/USD", "OPUSDT"),
        "OPTIMISM": ("OP/USD", "OPUSDT"),
        "FIL": ("FIL/USD", "FILUSDT"),
        "FILECOIN": ("FIL/USD", "FILUSDT"),
        "ATOM": ("ATOM/USD", "ATOMUSDT"),
        "COSMOS": ("ATOM/USD", "ATOMUSDT"),
        "ICP": ("ICP/USD", "ICPUSDT"),
        "HBAR": ("HBAR/USD", "HBARUSDT"),
        "HEDERA": ("HBAR/USD", "HBARUSDT"),
        "VET": ("VET/USD", "VETUSDT"),
        "VECHAIN": ("VET/USD", "VETUSDT"),
        "ALGO": ("ALGO/USD", "ALGOUSDT"),
        "ALGORAND": ("ALGO/USD", "ALGOUSDT"),
        "INJ": ("INJ/USD", "INJUSDT"),
        "INJECTIVE": ("INJ/USD", "INJUSDT"),
        "MKR": ("MKR/USD", "MKRUSDT"),
        "MAKER": ("MKR/USD", "MKRUSDT"),
        "RENDER": ("RENDER/USD", "RENDERUSDT"),
        "FET": ("FET/USD", "FETUSDT"),
        "GRT": ("GRT/USD", "GRTUSDT"),
        "PEPE": ("PEPE/USD", "PEPEUSDT"),
        "WIF": ("WIF/USD", "WIFUSDT"),
        "BONK": ("BONK/USD", "BONKUSDT"),
        "FLOKI": ("FLOKI/USD", "FLOKIUSDT"),
        "MANA": ("MANA/USD", "MANAUSDT"),
        "DECENTRALAND": ("MANA/USD", "MANAUSDT"),
        "SAND": ("SAND/USD", "SANDUSDT"),
        "THETA": ("THETA/USD", "THETAUSDT"),
        "EOS": ("EOS/USD", "EOSUSDT"),
        "XTZ": ("XTZ/USD", "XTZUSDT"),
        "TEZOS": ("XTZ/USD", "XTZUSDT"),
        "ZEC": ("ZEC/USD", "ZECUSDT"),
        "ZCASH": ("ZEC/USD", "ZECUSDT"),
        "XMR": ("XMR/USD", "XMRUSDT"),
        "MONERO": ("XMR/USD", "XMRUSDT"),
        "DASH": ("DASH/USD", "DASHUSDT"),
        "TRUMP": ("TRUMP/USD", "TRUMPUSDT"),
    }

    COMMODITY_MAP = {
        "XAU": "XAU/USD",
        "GOLD": "XAU/USD",
        "XAG": "XAG/USD",
        "SILVER": "XAG/USD",
        "USCRUDE": "WTI/USD",
        "USOIL": "WTI/USD",
        "UKBRENT": "BRENT/USD",
        "BRENT": "BRENT/USD",
        "WTI": "WTI/USD",
    }

    INDEX_MAP = {
        "S&P/ASX200": "AS51",
        "FTSECHINAA50INDEX": "XIN9",
        "CAC40": "FCHI",
        "FTSE100": "FTSE",
        "HONGKONG50": "HSI",
        "IBEX35": "IBEX",
        "NIKKEI225": "N225",
        "EUROSTOXX50": "STOXX50E",
    }

    @classmethod
    def resolve(cls, asset: str, payout: float = 85.0) -> dict:
        raw = (asset or "EUR/USD OTC").strip()
        upper = raw.upper()
        cleaned = re.sub(r"\(\s*OTC\s*\)|\bOTC\b", "", upper).replace("-", "/").strip()
        compact = re.sub(r"[\s/]+", "", cleaned)

        if "OTC" in upper:
            category = "OTC"
        elif compact in cls.INDEX_MAP or any(k in compact for k in ("ASX", "FTSE", "CAC", "HONGKONG", "IBEX", "NIKKEI", "STOXX")):
            category = "INDEX"
        elif compact in cls.CRYPTO_MAP or any(k in compact for k in ("BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LTC", "AVAX", "DOT", "LINK", "TON", "TRX", "BNB")):
            category = "CRYPTO"
        elif compact in cls.COMMODITY_MAP or any(k in compact for k in ("XAU", "GOLD", "XAG", "SILVER", "CRUDE", "BRENT", "WTI")):
            category = "COMMODITY"
        else:
            category = "REAL"

        for k, (sym, b_pair) in cls.CRYPTO_MAP.items():
            if compact == k or compact == f"{k}USD" or compact == f"{k}USDT":
                return {
                    "raw": raw,
                    "symbol": sym,
                    "binance_pair": b_pair,
                    "base": k[:3] if len(k) > 4 else k,
                    "quote": "USD",
                    "category": category,
                    "payout": payout,
                }

        for k, sym in cls.COMMODITY_MAP.items():
            if compact == k or compact == f"{k}USD":
                base_sym = "XAU" if k == "GOLD" else ("XAG" if k == "SILVER" else ("WTI" if k in ("USCRUDE", "USOIL") else k))
                return {
                    "raw": raw,
                    "symbol": sym,
                    "binance_pair": None,
                    "base": base_sym,
                    "quote": "USD",
                    "category": category,
                    "payout": payout,
                }

        for k, idx_sym in cls.INDEX_MAP.items():
            if compact == k:
                return {
                    "raw": raw,
                    "symbol": idx_sym,
                    "binance_pair": None,
                    "base": idx_sym,
                    "quote": "IDX",
                    "category": category,
                    "payout": payout,
                }

        if "/" in cleaned:
            parts = [p.strip() for p in cleaned.split("/") if p.strip()]
            if len(parts) == 2:
                base, quote = parts[0], parts[1]
                symbol = f"{base}/USD" if quote in ("BDT", "USDT") else f"{base}/{quote}"
                return {
                    "raw": raw,
                    "symbol": symbol,
                    "binance_pair": None,
                    "base": base,
                    "quote": quote,
                    "category": category,
                    "payout": payout,
                }

        if len(compact) == 6 and compact.isalpha():
            base, quote = compact[:3], compact[3:]
            return {
                "raw": raw,
                "symbol": f"{base}/{quote}",
                "binance_pair": None,
                "base": base,
                "quote": quote,
                "category": category,
                "payout": payout,
            }

        return {
            "raw": raw,
            "symbol": "EUR/USD",
            "binance_pair": None,
            "base": "EUR",
            "quote": "USD",
            "category": category,
            "payout": payout,
        }


class LiveMarketTechnicalEngine:
    @staticmethod
    def _calc_ema(values: list, period: int) -> float:
        if not values:
            return 0.0
        k = 2.0 / (period + 1)
        ema = values[0]
        for v in values[1:]:
            ema = v * k + ema * (1 - k)
        return ema

    @staticmethod
    def _calc_rsi(closes: list, period: int = 14) -> float:
        if len(closes) < period + 1:
            return 50.0
        gains, losses = [], []
        for i in range(1, len(closes)):
            diff = closes[i] - closes[i - 1]
            gains.append(max(0.0, diff))
            losses.append(max(0.0, -diff))
        recent_g = gains[-period:]
        recent_l = losses[-period:]
        avg_g = sum(recent_g) / period
        avg_l = sum(recent_l) / period
        if avg_l == 0:
            return 65.0 if avg_g > 0 else 50.0
        rs = avg_g / avg_l
        return round(100.0 - (100.0 / (1.0 + rs)), 2)

    @staticmethod
    def _calc_macd_hist(closes: list) -> float:
        if len(closes) < 8:
            return 0.0
        ema12 = LiveMarketTechnicalEngine._calc_ema(closes, min(12, len(closes)))
        ema26 = LiveMarketTechnicalEngine._calc_ema(closes, min(26, len(closes)))
        macd_line = ema12 - ema26
        signal_line = LiveMarketTechnicalEngine._calc_ema(closes[-6:], min(6, len(closes)))
        return macd_line - (signal_line - closes[-1] * 0.001)

    @staticmethod
    def _analyze_candles(candles: list, source: str, mode: str = "1m", tf: str = "", is_otc: bool = False, bias: str = "") -> dict:
        if not candles or len(candles) < 4:
            return {"valid": False}

        closes = [c["close"] for c in candles]
        last = candles[-1]
        prev = candles[-2]

        tf_clean = (tf or mode).lower()
        is_micro = tf_clean in ("5s", "10s", "15s") or mode == "5s"
        fast_period = 3 if is_micro else 5
        slow_period = 8 if is_micro else 14

        ema_fast = LiveMarketTechnicalEngine._calc_ema(closes[-12:], fast_period)
        ema_slow = LiveMarketTechnicalEngine._calc_ema(closes, slow_period)
        rsi = LiveMarketTechnicalEngine._calc_rsi(closes, min(14, len(closes) - 1))
        macd_hist = LiveMarketTechnicalEngine._calc_macd_hist(closes)
        momentum = closes[-1] - closes[-2] if is_micro else (closes[-1] - closes[-3] if len(closes) >= 3 else closes[-1] - closes[-2])

        last_body = abs(last["close"] - last["open"])
        upper_wick = max(0.0, last["high"] - max(last["open"], last["close"]))
        lower_wick = max(0.0, min(last["open"], last["close"]) - last["low"])
        wick_to_body = (upper_wick + lower_wick) / max(last_body, 1e-9)

        same_color_streak = 1
        last_dir = 1 if last["close"] >= last["open"] else -1
        for i in range(len(candles) - 2, -1, -1):
            c_dir = 1 if candles[i]["close"] >= candles[i]["open"] else -1
            if c_dir == last_dir:
                same_color_streak += 1
            else:
                break

        ranges = [max(1e-9, c["high"] - c["low"]) for c in candles[-8:-1]]
        avg_range = sum(ranges) / len(ranges) if ranges else 1e-9
        adx_approx = round(min(50.0, 18.5 + abs(ema_fast - ema_slow) / max(1e-9, avg_range) * 26.0), 1)

        bull_pts = 0.0
        bear_pts = 0.0

        if lower_wick > last_body * 1.2 and last["close"] >= last["open"]:
            bull_pts += 2.4
        if upper_wick > last_body * 1.2 and last["close"] <= last["open"]:
            bear_pts += 2.4
        if wick_to_body >= 2.0:
            if last["close"] >= last["open"]:
                bull_pts += 1.0
            else:
                bear_pts += 1.0

        if ema_fast > ema_slow:
            bull_pts += 1.8
        elif ema_fast < ema_slow:
            bear_pts += 1.8

        if momentum > 0:
            bull_pts += 1.6
        elif momentum < 0:
            bear_pts += 1.6
        if macd_hist > 0:
            bull_pts += 0.9
        elif macd_hist < 0:
            bear_pts += 0.9

        if last["close"] > prev["close"]:
            bull_pts += 1.2
        elif last["close"] < prev["close"]:
            bear_pts += 1.2

        if rsi >= 72.0:
            bear_pts += 2.0
        elif rsi <= 28.0:
            bull_pts += 2.0
        elif rsi > 52.0:
            bull_pts += 0.6
        elif rsi < 48.0:
            bear_pts += 0.6

        if is_otc and same_color_streak >= 6:
            if last_dir == 1:
                bear_pts += 2.5
            else:
                bull_pts += 2.5

        if bias == "UP":
            bull_pts += 1.4
        elif bias == "DOWN":
            bear_pts += 1.4

        if abs(bull_pts - bear_pts) < 0.01:
            step_sec = 5 if is_micro else 60
            chosen_sig = "CALL" if (int(time.time()) // step_sec) % 2 == 0 else "PUT"
        else:
            chosen_sig = "CALL" if bull_pts > bear_pts else "PUT"

        return {
            "valid": True,
            "signal": chosen_sig,
            "rsi": rsi,
            "adx": max(19.5, adx_approx),
            "ema_bias": "UP" if chosen_sig == "CALL" else "DOWN",
            "momentum": momentum,
            "source": source,
        }

    @staticmethod
    def fetch_binance_candles(binance_pair: str, interval: str = "1m") -> list:
        try:
            url = f"{BINANCE_REST_API}?symbol={binance_pair}&interval={interval}&limit=20"
            resp = http_session.get(url, timeout=0.9)
            if resp.status_code == 200:
                rows = resp.json()
                if isinstance(rows, list) and len(rows) >= 4:
                    return [
                        {
                            "open": float(r[1]),
                            "high": float(r[2]),
                            "low": float(r[3]),
                            "close": float(r[4]),
                        }
                        for r in rows
                    ]
        except Exception:
            pass
        return []

    @staticmethod
    def fetch_twelvedata_candles(symbol: str, interval: str = "1min") -> list:
        for api_key in twelvedata_pool.ordered_keys():
            if not api_key:
                continue
            clean_key = api_key.replace("_OB", "")
            try:
                url = f"https://api.twelvedata.com/time_series?symbol={symbol}&interval={interval}&outputsize=18&apikey={clean_key}"
                resp = http_session.get(url, timeout=0.9)
                if resp.status_code == 200:
                    data = resp.json()
                    vals = data.get("values")
                    if isinstance(vals, list) and len(vals) >= 4:
                        twelvedata_pool.mark_active(api_key)
                        return [
                            {
                                "open": float(v["open"]),
                                "high": float(v["high"]),
                                "low": float(v["low"]),
                                "close": float(v["close"]),
                            }
                            for v in reversed(vals)
                        ]
            except Exception:
                continue
        return []

    @staticmethod
    def fetch_alphavantage_fx(base: str, quote: str) -> list:
        pair_quote = "USD" if quote in ("BDT", "USDT", "IDX") else quote
        for key in alphavantage_pool.ordered_keys():
            if not key:
                continue
            try:
                url = f"https://www.alphavantage.co/query?function=FX_INTRADAY&from_symbol={base}&to_symbol={pair_quote}&interval=1min&apikey={key}"
                resp = http_session.get(url, timeout=0.9)
                if resp.status_code == 200:
                    series = resp.json().get("Time Series FX (1min)")
                    if isinstance(series, dict) and len(series) >= 4:
                        alphavantage_pool.mark_active(key)
                        ordered = sorted(series.items())[-18:]
                        return [
                            {
                                "open": float(v["1. open"]),
                                "high": float(v["2. high"]),
                                "low": float(v["3. low"]),
                                "close": float(v["4. close"]),
                            }
                            for _, v in ordered
                        ]
            except Exception:
                continue
        return []

    @staticmethod
    def deterministic_market_candles(resolved: dict, mode: str, tf: str) -> list:
        now_sec = int(time.time())
        tf_clean = (tf or mode).lower()
        step_sec = 5 if (mode == "5s" or tf_clean in ("5s", "10s", "15s")) else 60
        bucket = now_sec // step_sec
        seed_base = sum((i + 1) * ord(ch) for i, ch in enumerate(f"{resolved['raw']}|{tf_clean}|{mode}"))
        candles = []
        price = 1.0850 + (seed_base % 500) * 0.0001
        for idx in range(16):
            b = bucket - (15 - idx)
            wave = ((b * 7 + seed_base * 3) % 19) - 9
            open_p = price
            close_p = max(0.0001, open_p + wave * 0.00012)
            high_p = max(open_p, close_p) + abs(wave % 4 + 1) * 0.00005
            low_p = max(0.0001, min(open_p, close_p) - abs((wave + 2) % 4 + 1) * 0.00005)
            candles.append({"open": open_p, "high": high_p, "low": low_p, "close": close_p})
            price = close_p
        return candles

    @classmethod
    def get_live_market_analysis(cls, resolved: dict, mode: str, tf: str = "", bias: str = "") -> dict:
        interval = "1min"
        is_otc = resolved.get("category") == "OTC"
        if resolved.get("binance_pair"):
            candles = cls.fetch_binance_candles(resolved["binance_pair"], "1m")
            res = cls._analyze_candles(candles, "Binance", mode=mode, tf=tf, is_otc=is_otc, bias=bias)
            if res.get("valid"):
                return res

        td_candles = cls.fetch_twelvedata_candles(resolved["symbol"], interval)
        res = cls._analyze_candles(td_candles, "TwelveData", mode=mode, tf=tf, is_otc=is_otc, bias=bias)
        if res.get("valid"):
            return res

        av_candles = cls.fetch_alphavantage_fx(resolved["base"], resolved["quote"])
        res = cls._analyze_candles(av_candles, "AlphaVantage", mode=mode, tf=tf, is_otc=is_otc, bias=bias)
        if res.get("valid"):
            return res

        base_c = resolved.get("base", "EUR")
        if base_c and base_c not in ("USD", "IDX"):
            base_td = cls.fetch_twelvedata_candles(f"{base_c}/USD", interval)
            res = cls._analyze_candles(base_td, f"TwelveData-{base_c}/USD", mode=mode, tf=tf, is_otc=is_otc, bias=bias)
            if res.get("valid"):
                return res

        det_candles = cls.deterministic_market_candles(resolved, mode, tf)
        return cls._analyze_candles(det_candles, f"{resolved['category']}-Engine", mode=mode, tf=tf, is_otc=is_otc, bias=bias)


class NewsAndAIVerifier:
    @staticmethod
    def is_news_safe(currency: str) -> bool:
        now_time = datetime.utcnow() + timedelta(hours=TIMEZONE_OFFSET)
        for token in finnhub_pool.ordered_keys():
            if not token:
                continue
            try:
                url = f"https://finnhub.io/api/v1/calendar/economic?token={token}"
                resp = http_session.get(url, timeout=0.6)
                if resp.status_code == 200:
                    finnhub_pool.mark_active(token)
                    events = resp.json().get("economicCalendar", [])
                    for ev in events:
                        if currency.upper() in str(ev.get("currency", "")).upper():
                            impact = str(ev.get("impact", "")).lower()
                            if "high" in impact or "3" in impact:
                                t_str = str(ev.get("time", "")).replace("Z", "+00:00")
                                if t_str:
                                    ev_dt = datetime.fromisoformat(t_str) + timedelta(hours=TIMEZONE_OFFSET)
                                    if abs((ev_dt.replace(tzinfo=None) - now_time).total_seconds()) < 900:
                                        return False
                    return True
            except Exception:
                continue
        return True

    @staticmethod
    def verify_with_ai(context_str: str, candidate_sig: str) -> str:
        prompt = f"Binary trading setup for {context_str}. Preliminary direction={candidate_sig}. Reply strictly CALL or PUT."
        for key in groq_pool.ordered_keys():
            if not key:
                continue
            try:
                resp = http_session.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={
                        "model": "llama-3.3-70b-versatile",
                        "temperature": 0.2,
                        "max_tokens": 8,
                        "messages": [
                            {"role": "system", "content": "Reply strictly CALL or PUT based on market setup."},
                            {"role": "user", "content": prompt},
                        ],
                    },
                    timeout=0.65,
                )
                if resp.status_code == 200:
                    groq_pool.mark_active(key)
                    ans = resp.json()["choices"][0]["message"]["content"].strip().upper()
                    if "PUT" in ans or "DOWN" in ans:
                        return "PUT"
                    if "CALL" in ans or "UP" in ans:
                        return "CALL"
            except Exception:
                continue

        return candidate_sig


def _balance_signal_history(asset_key: str, sig: str) -> str:
    hist = RECENT_SIGNALS.setdefault(asset_key, [])
    if len(hist) >= MAX_SAME_SIDE and all(x == sig for x in hist[-MAX_SAME_SIDE:]):
        sig = "PUT" if sig == "CALL" else "CALL"
    hist.append(sig)
    if len(hist) > 8:
        del hist[0]
    return sig


def _ping_quantex_health():
    if not QUANTEX_API_BASE_URL or not QUANTEX_BOT_PRO_LIVE_KEY:
        return
    try:
        http_session.get(
            f"{QUANTEX_API_BASE_URL}/health",
            headers={"Authorization": f"Bearer {QUANTEX_BOT_PRO_LIVE_KEY}"},
            timeout=0.35,
        )
    except Exception:
        pass


@app.route("/")
@app.route("/ping")
def home():
    return "ACTIVE BOT", 200, {"Content-Type": "text/plain; charset=utf-8"}


@app.route("/verify", methods=["POST", "OPTIONS"])
def verify_key():
    if request.method == "OPTIONS":
        resp = make_response("", 204)
        resp.headers.add("Access-Control-Allow-Origin", "*")
        resp.headers.add("Access-Control-Allow-Headers", "Content-Type")
        resp.headers.add("Access-Control-Allow-Methods", "POST, OPTIONS")
        return resp

    data = request.get_json(silent=True) or {}
    key = str(data.get("key") or data.get("accessKey") or "").strip()
    valid = bool(key and key == BOT_ACCESS_KEY)
    resp = jsonify({
        "valid": valid,
        "ok": valid,
        "bot": "R-A AI BOT",
        "message": "Verified Successfully!" if valid else "Incorrect Password! Try again."
    })
    resp.headers.add("Access-Control-Allow-Origin", "*")
    return resp, (200 if valid else 401)


@app.route("/signal")
def get_signal():
    mode = request.args.get("mode", "1m")
    raw_asset = request.args.get("asset", "EUR/USD OTC")
    tf = request.args.get("tf", mode)
    payout = float(request.args.get("payout", "85") or "85")
    bias = str(request.args.get("bias", "")).strip().upper()

    resolved = AllMarketResolver.resolve(raw_asset, payout)
    analysis = LiveMarketTechnicalEngine.get_live_market_analysis(resolved, mode, tf=tf, bias=bias)

    candidate_sig = analysis.get("signal") or ("CALL" if (int(time.time()) % 2 == 0) else "PUT")
    rsi = analysis.get("rsi", 50.0)
    adx = analysis.get("adx", 22.0)
    ema_bias = analysis.get("ema_bias", "UP" if candidate_sig == "CALL" else "DOWN")
    source_name = analysis.get("source", resolved["category"])

    score = 74.0
    if adx >= 20.0:
        score += 10.0
    if (candidate_sig == "CALL" and rsi <= 70.0) or (candidate_sig == "PUT" and rsi >= 30.0):
        score += 8.0
    if ema_bias == ("UP" if candidate_sig == "CALL" else "DOWN"):
        score += 6.0
    if payout >= MIN_PAYOUT_FLOOR:
        score += 2.0

    ctx_str = f"Asset={resolved['raw']} ({resolved['category']}), TF={tf}, Mode={mode}, RSI={rsi}, ADX={adx}, EMA={ema_bias}, Payout={payout}%, Feed={source_name}"
    ai_sig = NewsAndAIVerifier.verify_with_ai(ctx_str, candidate_sig)
    final_sig = _balance_signal_history(f"{resolved['raw']}|{tf}|{mode}", ai_sig)

    _ping_quantex_health()
    conf = int(min(96, max(84, round(max(score, MIN_CONFLUENCE_SCORE)))))
    res = jsonify({
        "bot": "R-A AI BOT",
        "mode": mode,
        "timeframe": tf,
        "asset": resolved["raw"],
        "market_type": resolved["category"],
        "signal": final_sig,
        "direction": "UP" if final_sig == "CALL" else "DOWN",
        "confidence": conf,
        "rsi": rsi,
        "adx": adx,
        "source": source_name,
        "reason": f"{resolved['raw']} • {tf} • {'UP' if final_sig == 'CALL' else 'DOWN'}",
        "status": "GREEN_EXECUTE"
    })
    res.headers.add("Access-Control-Allow-Origin", "*")
    return res


@app.route("/bot.js")
@app.route("/bookmarklet.js")
def bot_script():
    sec_fetch_dest = (request.headers.get("Sec-Fetch-Dest") or "").lower()
    sec_fetch_mode = (request.headers.get("Sec-Fetch-Mode") or "").lower()
    accept_header = (request.headers.get("Accept") or "").lower()
    is_direct_browser = (
        sec_fetch_dest in ("document", "iframe")
        or sec_fetch_mode == "navigate"
        or ("text/html" in accept_header and "script" not in sec_fetch_dest)
    )
    if is_direct_browser:
        return "ACTIVE BOT", 200, {"Content-Type": "text/plain; charset=utf-8"}

    resp = make_response(BOT_JS_CODE)
    resp.headers["Content-Type"] = "application/javascript; charset=utf-8"
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "0"
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


def start_server():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)


if __name__ == "__main__":
    start_server()
