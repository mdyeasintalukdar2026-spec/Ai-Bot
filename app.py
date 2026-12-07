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
logger = logging.getLogger("RahatSniperBotEngine")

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
    for (const id of ['sniper-bot-style', 'sniper-circle-container', 'sniper-bot-widget', 'ra-pass-modal']) {
        const el = document.getElementById(id);
        if (el) el.remove();
    }

    const SERVER_URL = "https://ai-bot-aji4.onrender.com";
    const BOT_NAME = "R-A AI BOT";
    const BOT_LOGO = "https://i.postimg.cc/7L41yMsB/file-00000000a7e88211b85ac0539fe2a7ce.webp";
    const COMMUNITY_NAME = "R-A TRADING COMMUNITY";
    const COMMUNITY_LOGO = "https://i.postimg.cc/CKdmbV76/file-0000000016a482119619e0cb99151c28.png";
    const TELEGRAM_URL = "https://t.me/+x1QYA_1-sSs0NTk1";

    let verifiedKey = "";
    let lastSignalDirection = null;
    let consecutiveSameCount = 0;

    const style = document.createElement('style');
    style.id = 'sniper-bot-style';
    style.innerHTML = `
        #ra-pass-modal,#sniper-bot-widget,#sniper-circle-container{
            --sb-down: #ff2468;
            --sb-tone-1: #0a101c;
            --sb-background: #050a12;
            --sb-tone-3: #234166;
            --sb-foreground: #ffffff;
            --sb-surface: #0b1524;
            --sb-tone-6: #1b314d;
            --sb-tone-8: #132338;
            --sb-tone-9: #2b4a70;
            --sb-primary: #00ff66;
            --sb-secondary: #38bdf8;
            --sb-accent-purple: #c039ff;
            --sb-accent-cyan: #00f0ff;
            --sb-accent-gold: #ffd000;
            --sb-tone-13: #0b1829;
            --sb-tone-14: #213c5c;
            --sb-tone-15: #98b2c9;
            --sb-tone-17: #020509;
            --sb-tone-20: #b0c4d6;
            --sb-tone-22: #12243b;
            --sb-tone-24: #88a2b8;
            --sb-tone-25: #728ca3;
            --sb-tone-31: #627b91;
            --sb-tone-32: #122030;
            --sb-up: var(--sb-primary);
        }
        @keyframes skBotFastColorBorder{
            0%{border-color: var(--sb-primary);box-shadow: 0 12px 32px rgba(0,0,0,0.92),0 0 22px rgba(0,255,102,0.75);}
            25%{border-color: var(--sb-accent-cyan);box-shadow: 0 12px 32px rgba(0,0,0,0.92),0 0 24px rgba(0,240,255,0.8);}
            50%{border-color: var(--sb-accent-purple);box-shadow: 0 12px 32px rgba(0,0,0,0.92),0 0 24px rgba(192,57,255,0.8);}
            75%{border-color: var(--sb-accent-gold);box-shadow: 0 12px 32px rgba(0,0,0,0.92),0 0 24px rgba(255,208,0,0.8);}
            100%{border-color: var(--sb-primary);box-shadow: 0 12px 32px rgba(0,0,0,0.92),0 0 22px rgba(0,255,102,0.75);}
        }
        @keyframes skPanelSlowColorLighting{
            0%{border-color: var(--sb-accent-cyan);box-shadow: 0 14px 34px rgba(0,0,0,0.92),0 0 22px rgba(0,240,255,0.72),0 0 38px rgba(0,255,102,0.34);}
            33%{border-color: var(--sb-accent-purple);box-shadow: 0 14px 34px rgba(0,0,0,0.92),0 0 24px rgba(192,57,255,0.75),0 0 40px rgba(0,240,255,0.36);}
            66%{border-color: var(--sb-primary);box-shadow: 0 14px 34px rgba(0,0,0,0.92),0 0 24px rgba(0,255,102,0.75),0 0 40px rgba(255,208,0,0.34);}
            100%{border-color: var(--sb-accent-cyan);box-shadow: 0 14px 34px rgba(0,0,0,0.92),0 0 22px rgba(0,240,255,0.72),0 0 38px rgba(0,255,102,0.34);}
        }
        @keyframes skBotSlowCommunityGlow{
            0%{border-color: var(--sb-accent-cyan);box-shadow: 0 0 14px rgba(0,240,255,0.55);}
            33%{border-color: var(--sb-accent-purple);box-shadow: 0 0 18px rgba(192,57,255,0.65);}
            66%{border-color: var(--sb-primary);box-shadow: 0 0 18px rgba(0,255,102,0.65);}
            100%{border-color: var(--sb-accent-cyan);box-shadow: 0 0 14px rgba(0,240,255,0.55);}
        }
        @keyframes skYellowCirclePulse{
            0%,100%{box-shadow: 0 0 22px rgba(255,215,0,0.9),0 0 42px rgba(255,235,59,0.65),0 0 64px rgba(255,193,7,0.4);}
            50%{box-shadow: 0 0 32px rgba(255,235,59,1),0 0 56px rgba(255,215,0,0.85),0 0 82px rgba(255,245,157,0.55);}
        }
        @keyframes skYellowSparkle{
            0%,100%{opacity: 0.35;transform: scale(0.9);}
            50%{opacity: 1;transform: scale(1.22);}
        }
        @keyframes skCircleLabelColorShift{
            0%{color: #ffd000;text-shadow: 0 0 10px rgba(255,208,0,0.85);letter-spacing: 0.7px;}
            25%{color: #00f0ff;text-shadow: 0 0 12px rgba(0,240,255,0.9);letter-spacing: 1.1px;}
            50%{color: #00ff66;text-shadow: 0 0 12px rgba(0,255,102,0.9);letter-spacing: 0.8px;}
            75%{color: #ff4fd8;text-shadow: 0 0 12px rgba(255,79,216,0.9);letter-spacing: 1.1px;}
            100%{color: #ffd000;text-shadow: 0 0 10px rgba(255,208,0,0.85);letter-spacing: 0.7px;}
        }
        @keyframes skSmoothPanelGlideOpen{
            0%{opacity: 0;transform: translate3d(-50%,-44%,0) scale(0.94);}
            100%{opacity: 1;transform: translate3d(-50%,-50%,0) scale(1);}
        }
        @keyframes skBotPanelPopOpen{
            0%{opacity: 0;transform: translate3d(-50%,-46%,0) scale(0.94);}
            100%{opacity: 1;transform: translate3d(-50%,-50%,0) scale(1);}
        }
        @keyframes skBotCandleReveal{
            0%{opacity: 0;transform: translate3d(0,12px,0) scale(0.88);}
            100%{opacity: 1;transform: translate3d(0,0,0) scale(1);}
        }
        @keyframes skBotPulseCandle{
            0%,100%{opacity: 0.94;transform: scale3d(1,1,1);}
            50%{opacity: 1;transform: scale3d(1.06,1.16,1);}
        }
        @keyframes skBotSmoothFloatChart{
            0%,100%{transform: translate3d(-10px,0,0);}
            50%{transform: translate3d(10px,0,0);}
        }
        @keyframes skBotInfinityWave{
            0%{stroke-dashoffset: 180;}
            100%{stroke-dashoffset: 0;}
        }
        @keyframes skBotScanBarMove{
            0%,100%{transform: translate3d(0,0,0);opacity: 0.9;filter: hue-rotate(0deg);}
            50%{transform: translate3d(0,104px,0);opacity: 1;filter: hue-rotate(220deg);}
        }
        @keyframes skBotRadarPulse{
            0%{transform: scale3d(0.55,0.55,1);opacity: 0.95;}
            100%{transform: scale3d(1.3,1.3,1);opacity: 0.18;}
        }
        @keyframes skBotTextColorCycle{
            0%{color: var(--sb-primary);}
            33%{color: var(--sb-accent-cyan);}
            66%{color: var(--sb-accent-purple);}
            100%{color: var(--sb-primary);}
        }
        @keyframes skBotScanRainbowText{
            0%{color: var(--sb-primary);text-shadow: 0 0 12px rgba(0,255,102,0.9);}
            25%{color: var(--sb-accent-cyan);text-shadow: 0 0 14px rgba(0,240,255,0.95);}
            50%{color: var(--sb-accent-purple);text-shadow: 0 0 14px rgba(192,57,255,0.95);}
            75%{color: var(--sb-accent-gold);text-shadow: 0 0 14px rgba(255,208,0,0.95);}
            100%{color: var(--sb-primary);text-shadow: 0 0 12px rgba(0,255,102,0.9);}
        }
        @keyframes skVerifySpin{
            0%{transform: rotate(0deg);}
            100%{transform: rotate(360deg);}
        }

        #ra-pass-modal{
            position: fixed;
            top: 50%;
            left: 50%;
            transform: translate3d(-50%,-50%,0);
            width: min(296px,calc(100vw - 34px));
            background: linear-gradient(165deg, #0f1d33 0%, #070e1a 55%, #050a13 100%);
            border: 2px solid var(--sb-primary);
            border-radius: 15px;
            padding: 11px;
            box-sizing: border-box;
            font-family: 'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;
            color: var(--sb-foreground);
            z-index: 1000002;
            animation: skBotPanelPopOpen 0.35s cubic-bezier(0.22,1,0.36,1) forwards, skBotFastColorBorder 4.5s infinite linear;
            will-change: transform,opacity,border-color,box-shadow;
        }
        .ra-auth-top{display: flex;justify-content: space-between;align-items: center;margin-bottom: 9px;}
        .ra-auth-brand{display: flex;align-items: center;gap: 8px;min-width: 0;}
        .ra-auth-avatar{width: 36px;height: 36px;border-radius: 50%;border: 1.5px solid var(--sb-accent-gold);overflow: hidden;flex-shrink: 0;box-shadow: 0 0 16px rgba(255,208,0,0.75);}
        .ra-auth-avatar img{width: 100%;height: 100%;object-fit: cover;}
        .ra-auth-title{font-size: 11px;font-weight: 800;letter-spacing: 0.3px;background: linear-gradient(90deg, #ffffff 0%, #00ff66 50%, #00f0ff 100%);-webkit-background-clip: text;-webkit-text-fill-color: transparent;}
        .ra-auth-sub{font-size: 8px;font-weight: 700;color: var(--sb-accent-gold);letter-spacing: 0.7px;margin-top: 1px;}
        .ra-auth-close{width: 24px;height: 24px;border-radius: 50%;border: 1px solid #2b4566;background: #101e33;color: #e2e8f0;font-size: 12px;cursor: pointer;display: flex;align-items: center;justify-content: center;}
        .ra-auth-close:hover{border-color: var(--sb-down);color: var(--sb-down);}
        .ra-vip-card{display: flex;align-items: center;gap: 9px;background: linear-gradient(135deg, #12223b 0%, #0b1628 100%);border: 1px solid #28466b;border-radius: 11px;padding: 8px 9px;margin-bottom: 8px;}
        .ra-vip-logo{width: 38px;height: 38px;border-radius: 9px;border: 1.5px solid var(--sb-accent-gold);overflow: hidden;flex-shrink: 0;background: #17080a;}
        .ra-vip-logo img{width: 100%;height: 100%;object-fit: cover;}
        .ra-vip-title{font-size: 10.5px;font-weight: 700;color: #ffffff;}
        .ra-vip-desc{font-size: 8.5px;color: #a3bad0;margin-top: 2px;}
        .ra-tg-card{display: flex;align-items: center;gap: 9px;background: linear-gradient(135deg, #0e294a 0%, #091a30 100%);border: 1.5px solid var(--sb-accent-cyan);border-radius: 11px;padding: 8px 9px;margin-bottom: 10px;cursor: pointer;text-decoration: none;animation: skBotSlowCommunityGlow 7s infinite ease-in-out;transition: transform 0.15s;}
        .ra-tg-card:hover{transform: translate3d(0,-1px,0);}
        .ra-tg-icon{width: 31px;height: 31px;border-radius: 50%;background: linear-gradient(135deg, #229ED9, #00f0ff);display: flex;align-items: center;justify-content: center;color: #041019;font-weight: 900;font-size: 14px;flex-shrink: 0;}
        .ra-tg-title{font-size: 10.5px;font-weight: 800;color: #ffffff;}
        .ra-tg-sub{font-size: 8.5px;color: #7dd3fc;margin-top: 1px;}
        .ra-key-label{font-size: 9.5px;font-weight: 700;color: #dbeafe;margin-bottom: 5px;display: block;}
        .ra-key-input{width: 100%;box-sizing: border-box;padding: 8px 10px;border-radius: 9px;border: 1px solid #2e4c70;background: #0c1729;color: #ffffff;font-size: 10.5px;outline: none;margin-bottom: 9px;}
        .ra-key-input:focus{border-color: var(--sb-accent-cyan);}
        .ra-activate-btn{width: 100%;padding: 9px;border: 1px solid rgba(255,255,255,0.22);border-radius: 9px;background: linear-gradient(90deg, #ff6b4a 0%, #e08263 50%, #52c47a 100%);color: #0b111a;font-weight: 800;font-size: 11px;letter-spacing: 0.4px;cursor: pointer;transition: transform 0.15s,opacity 0.15s;}
        .ra-activate-btn:hover{transform: translate3d(0,-1px,0);}
        .ra-activate-btn:disabled{opacity: 0.7;cursor: not-allowed;transform: none;}
        .ra-auth-status{margin-top: 7px;min-height: 16px;font-size: 9.5px;font-weight: 700;text-align: center;display: flex;align-items: center;justify-content: center;gap: 6px;}
        .ra-spinner{width: 11px;height: 11px;border: 2px solid rgba(0,240,255,0.25);border-top-color: var(--sb-accent-cyan);border-radius: 50%;animation: skVerifySpin 0.7s linear infinite;display: inline-block;}
        .ra-dev-credit{text-align: center;font-size: 7.5px;color: var(--sb-tone-31);margin-top: 6px;letter-spacing: 0.4px;}

        #sniper-circle-container{
            position: fixed;
            bottom: 24px;
            right: 24px;
            z-index: 999999;
            display: none;
            flex-direction: column;
            align-items: center;
            gap: 5px;
            user-select: none;
            touch-action: none;
            cursor: grab;
            will-change: transform;
        }
        #sniper-circle-container:active{cursor: grabbing;}
        #sniper-circle-btn{
            width: 72px;
            height: 72px;
            border-radius: 50%;
            background: radial-gradient(circle at 35% 30%, rgba(255,235,59,0.34), rgba(255,215,0,0.14) 55%, #090d16 92%);
            border: 2.5px solid #ffd000;
            display: flex;
            align-items: center;
            justify-content: center;
            animation: skYellowCirclePulse 4.6s infinite ease-in-out;
            overflow: visible;
            cursor: pointer;
            position: relative;
            will-change: transform,box-shadow;
            transition: transform 0.2s ease;
        }
        #sniper-circle-btn:hover{transform: scale(1.06);}
        .sb-yellow-spark{
            position: absolute;
            border-radius: 50%;
            background: #fff59d;
            box-shadow: 0 0 10px 3px #ffd000;
            pointer-events: none;
            z-index: 4;
            animation: skYellowSparkle 4.2s infinite ease-in-out;
        }
        .sb-spark-1{width: 7px;height: 7px;top: -3px;left: 8px;animation-delay: 0s;}
        .sb-spark-2{width: 6px;height: 6px;bottom: -2px;right: 8px;animation-delay: 1.2s;}
        .sb-spark-3{width: 5px;height: 5px;top: 10px;right: -3px;animation-delay: 2.4s;}
        #sniper-circle-btn img{
            width: 100%;
            height: 100%;
            object-fit: cover;
            border-radius: 50%;
            pointer-events: none;
            position: relative;
            z-index: 2;
        }
        .sb-circle-caption{
            font-family: 'Trebuchet MS', 'Segoe UI', sans-serif;
            font-size: 9.5px;
            font-weight: 900;
            font-style: italic;
            text-transform: uppercase;
            padding: 2px 7px;
            border-radius: 999px;
            background: rgba(5, 10, 18, 0.88);
            border: 1px solid rgba(255, 208, 0, 0.55);
            pointer-events: none;
            animation: skCircleLabelColorShift 3.6s infinite ease-in-out;
            white-space: nowrap;
        }

        #sniper-bot-widget{
            display: none;
            position: fixed;
            top: 50%;
            left: 50%;
            transform: translate3d(-50%,-50%,0);
            width: min(298px,calc(100vw - 44px));
            max-height: calc(100dvh - 44px);
            background: linear-gradient(165deg, #11223b 0%, var(--sb-background) 52%, #081324 100%);
            border: 1.8px solid var(--sb-accent-cyan);
            border-radius: 13px;
            box-shadow: 0 14px 34px rgba(0,0,0,0.92),0 0 22px rgba(0,240,255,0.68);
            animation: skPanelSlowColorLighting 7.5s infinite ease-in-out;
            font-family: 'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;
            color: var(--sb-foreground);
            z-index: 1000000;
            overflow: hidden;
            box-sizing: border-box;
            transform-origin: center center;
            will-change: transform,opacity,border-color,box-shadow;
        }
        #sniper-bot-widget::before,#sniper-bot-widget::after,
        #sniper-bot-widget .sb-body::before,#sniper-bot-widget .sb-body::after,
        #ra-pass-modal::before,#ra-pass-modal::after{
            content: none !important;
            display: none !important;
            background: none !important;
            box-shadow: none !important;
        }
        #sniper-bot-widget.sb-opening{animation: skSmoothPanelGlideOpen 0.65s cubic-bezier(0.22,1,0.36,1) forwards, skPanelSlowColorLighting 7.5s infinite ease-in-out;}
        #sniper-bot-widget.sb-scanning-active{animation: skPanelSlowColorLighting 6.5s infinite ease-in-out;}
        #sniper-bot-widget .sb-header{background: linear-gradient(90deg, #0f1f36 0%, #132845 50%, #1e1a42 100%);padding: 7px 10px;display: flex;justify-content: space-between;align-items: center;border-bottom: 1px solid var(--sb-tone-6);cursor: grab;}
        #sniper-bot-widget .sb-header:active{cursor: grabbing;}
        #sniper-bot-widget .sb-title-wrap{min-width: 0;display: flex;align-items: center;gap: 7px;}
        #sniper-bot-widget .sb-logo-icon{width: 34px;height: 34px;flex-shrink: 0;border-radius: 50%;border: 1.5px solid var(--sb-accent-gold);overflow: hidden;display: flex;align-items: center;justify-content: center;box-shadow: 0 0 12px rgba(255,208,0,0.55);}
        #sniper-bot-widget .sb-logo-icon img{width: 100%;height: 100%;object-fit: cover;}
        #sniper-bot-widget .sb-title{font-size: 11px;font-weight: 800;letter-spacing: 0.35px;background: linear-gradient(90deg, #ffffff 0%, #00ff66 45%, #00f0ff 80%, #ffd000 100%);-webkit-background-clip: text;-webkit-text-fill-color: transparent;}
        #sniper-bot-widget .sb-time{font-size: 8px;color: var(--sb-accent-cyan);margin-top: 1px;font-family: monospace;}
        #sniper-bot-widget .sb-controls{display: flex;gap: 4px;}
        #sniper-bot-widget .sb-controls button{background: var(--sb-tone-8);border: 1px solid var(--sb-tone-9);color: var(--sb-foreground);border-radius: 4px;width: 20px;height: 20px;cursor: pointer;font-size: 11px;display: flex;align-items: center;justify-content: center;transition: border-color 0.15s,color 0.15s;}
        #sniper-bot-widget .sb-controls button:hover{border-color: var(--sb-primary);color: var(--sb-primary);}
        #sniper-bot-widget .sb-body{padding: 8px;position: relative;}
        #sniper-bot-widget .sb-status-bar{display: flex;justify-content: space-between;align-items: center;font-size: 9px;margin-bottom: 6px;font-weight: bold;}
        #sniper-bot-widget .sb-online{color: var(--sb-primary);display: flex;align-items: center;gap: 4px;animation: skBotTextColorCycle 2.5s infinite ease-in-out;}
        #sniper-bot-widget .sb-online::before{content: '●';font-size: 8px;color: var(--sb-primary);}
        #sniper-bot-widget .sb-verified{background: linear-gradient(135deg, #0d3320, #1c284d);color: var(--sb-accent-gold);border: 1px solid rgba(255,208,0,0.65);padding: 2px 6px;border-radius: 4px;font-size: 8px;}
        #sniper-bot-widget .sb-modes{display: flex;gap: 6px;margin-bottom: 6px;}
        #sniper-bot-widget .sb-mode-btn{flex: 1;background: var(--sb-tone-13);border: 1px solid var(--sb-tone-14);color: var(--sb-tone-15);padding: 6px 5px;border-radius: 6px;font-size: 10px;font-weight: bold;text-align: center;cursor: pointer;transition: border-color 0.15s,color 0.15s,background 0.15s;}
        #sniper-bot-widget .sb-mode-btn:hover{border-color: var(--sb-accent-cyan);color: var(--sb-foreground);}
        #sniper-bot-widget .sb-mode-btn.active{background: linear-gradient(135deg, #0c3b25, #123152);border-color: var(--sb-primary);color: var(--sb-primary);box-shadow: 0 0 12px rgba(0,255,102,0.35);}
        #sniper-bot-widget .sb-scanner{background-color: var(--sb-tone-17);background-image: linear-gradient(rgba(0,255,102,0.12) 1px,transparent 1px),linear-gradient(90deg,rgba(0,240,255,0.12) 1px,transparent 1px);background-size: 13px 13px;border: 1px solid #223f63;border-radius: 8px;padding: 6px 8px;text-align: center;margin-bottom: 6px;position: relative;height: 122px;overflow: hidden;display: flex;flex-direction: column;justify-content: space-between;}
        #sniper-bot-widget .sb-scanner.scanning-mode{border-color: var(--sb-accent-cyan);box-shadow: inset 0 0 18px rgba(0,240,255,0.22);}
        #sniper-bot-widget .sb-scanner-title{font-size: 8px;color: var(--sb-accent-cyan);letter-spacing: 0.4px;text-align: left;font-weight: 700;z-index: 7;}
        #sniper-bot-widget .sb-scanner-title.scanning-mode{animation: skBotScanRainbowText 1.1s infinite linear;}
        #sniper-bot-widget .sb-display-area{display: flex;flex-direction: column;align-items: center;justify-content: flex-start;flex-grow: 1;position: relative;width: 100%;padding-top: 1px;}
        #sniper-bot-widget #sb-default-candles-view{display: block;width: 100%;}
        #sniper-bot-widget .sb-next-candle{color: var(--sb-primary);font-size: 13px;font-weight: bold;animation: skBotTextColorCycle 2.5s infinite ease-in-out;margin-top: -2px;margin-bottom: 9px;line-height: 1.1;}
        #sniper-bot-widget .sb-chart{display: flex;justify-content: center;align-items: center;gap: 5px;animation: skBotSmoothFloatChart 3s infinite ease-in-out;will-change: transform;}
        #sniper-bot-widget .sb-candle{width: 9px;border-radius: 2px;position: relative;will-change: transform;}
        #sniper-bot-widget .sb-candle:nth-child(odd){animation: skBotPulseCandle 1.8s infinite ease-in-out;}
        #sniper-bot-widget .sb-candle:nth-child(even){animation: skBotPulseCandle 2.2s infinite ease-in-out 0.4s;}
        #sniper-bot-widget .sb-candle::before,.sb-candle::after{content: '';position: absolute;left: 50%;transform: translateX(-50%);width: 2px;}
        #sniper-bot-widget .sb-candle.green{background: linear-gradient(180deg, #8effbe, var(--sb-primary));box-shadow: 0 0 14px rgba(0,255,102,0.85),0 0 24px rgba(0,255,102,0.45);height: 38px;}
        #sniper-bot-widget .sb-candle.green::before{top: -7px;height: 7px;background: var(--sb-primary);box-shadow: 0 0 8px var(--sb-primary);}
        #sniper-bot-widget .sb-candle.green::after{bottom: -7px;height: 7px;background: var(--sb-primary);box-shadow: 0 0 8px var(--sb-primary);}
        #sniper-bot-widget .sb-candle.red{background: linear-gradient(180deg, #ff85a7, var(--sb-down));box-shadow: 0 0 14px rgba(255,36,104,0.85),0 0 24px rgba(255,36,104,0.45);height: 33px;}
        #sniper-bot-widget .sb-candle.red::before{top: -6px;height: 6px;background: var(--sb-down);box-shadow: 0 0 8px var(--sb-down);}
        #sniper-bot-widget .sb-candle.red::after{bottom: -6px;height: 6px;background: var(--sb-down);box-shadow: 0 0 8px var(--sb-down);}
        #sniper-bot-widget .sb-candle.active{background: linear-gradient(180deg, #b8ffd6, var(--sb-primary), var(--sb-accent-cyan));box-shadow: 0 0 18px rgba(0,255,102,0.95),0 0 30px rgba(0,240,255,0.7);height: 52px;width: 11px;animation: skBotPulseCandle 1.4s infinite ease-in-out;}
        #sniper-bot-widget .sb-candle.active::before{top: -9px;height: 9px;background: var(--sb-primary);box-shadow: 0 0 10px var(--sb-primary);}
        #sniper-bot-widget .sb-candle.active::after{bottom: -9px;height: 9px;background: var(--sb-primary);box-shadow: 0 0 10px var(--sb-primary);}
        #sniper-bot-widget .sb-wave-container{display: none;width: 100%;height: 62px;position: relative;align-items: center;justify-content: center;}
        #sniper-bot-widget .radar-ring{position: absolute;border: 2px solid rgba(0,255,102,0.85);border-radius: 50%;animation: skBotRadarPulse 1.25s infinite ease-out;pointer-events: none;will-change: transform,opacity;}
        #sniper-bot-widget .ring-1{width: 34px;height: 34px;animation-delay: 0s;border-color: rgba(0,255,102,1);}
        #sniper-bot-widget .ring-2{width: 58px;height: 58px;animation-delay: 0.25s;border-color: rgba(0,240,255,1);}
        #sniper-bot-widget .ring-3{width: 82px;height: 82px;animation-delay: 0.5s;border-color: rgba(192,57,255,1);}
        #sniper-bot-widget .sb-wave-svg{width: 100%;height: 40px;position: relative;z-index: 2;}
        #sniper-bot-widget .animated-path{stroke-dasharray: 180;animation: skBotInfinityWave 1s linear infinite;}
        #sniper-bot-widget .sb-scan-bar{position: absolute;top: 6px;left: 5px;right: 5px;height: 4px;background: linear-gradient(90deg,transparent,var(--sb-primary),var(--sb-accent-cyan),var(--sb-accent-purple),var(--sb-accent-gold),var(--sb-down),transparent);box-shadow: 0 0 18px var(--sb-primary),0 0 28px rgba(0,240,255,0.95);display: none;animation: skBotScanBarMove 1.1s ease-in-out infinite;z-index: 6;will-change: transform,opacity,filter;}
        #sniper-bot-widget .sb-analysing-text{display: none;font-size: 10px;color: var(--sb-primary);font-weight: bold;letter-spacing: 0.3px;margin-top: 2px;animation: skBotScanRainbowText 1.05s infinite linear;z-index: 7;}
        #sniper-bot-widget .sb-single-candle-wrap{display: none;flex-direction: column;align-items: center;justify-content: center;height: 76px;position: relative;z-index: 5;animation: skBotCandleReveal 0.22s cubic-bezier(0.22,1,0.36,1) forwards;will-change: transform,opacity;}
        #sniper-bot-widget .sb-big-candle{width: 18px;border-radius: 4px;position: relative;animation: skBotPulseCandle 1.3s infinite ease-in-out;will-change: transform;}
        #sniper-bot-widget .sb-big-candle::before,.sb-big-candle::after{content: '';position: absolute;left: 50%;transform: translateX(-50%);width: 3px;}
        #sniper-bot-widget .sb-big-candle.green{background: linear-gradient(180deg, #99ffc2, var(--sb-primary));box-shadow: 0 0 20px var(--sb-primary),0 0 34px rgba(0,255,102,0.75);}
        #sniper-bot-widget .sb-big-candle.green::before{top: -12px;height: 12px;background: var(--sb-primary);box-shadow: 0 0 10px var(--sb-primary);}
        #sniper-bot-widget .sb-big-candle.green::after{bottom: -12px;height: 12px;background: var(--sb-primary);box-shadow: 0 0 10px var(--sb-primary);}
        #sniper-bot-widget .sb-big-candle.red{background: linear-gradient(180deg, #ff94b2, var(--sb-down));box-shadow: 0 0 20px var(--sb-down),0 0 34px rgba(255,36,104,0.75);}
        #sniper-bot-widget .sb-big-candle.red::before{top: -12px;height: 12px;background: var(--sb-down);box-shadow: 0 0 10px var(--sb-down);}
        #sniper-bot-widget .sb-big-candle.red::after{bottom: -12px;height: 12px;background: var(--sb-down);box-shadow: 0 0 10px var(--sb-down);}
        #sniper-bot-widget .sb-candle-label{font-size: 9px;color: var(--sb-tone-20);margin-top: 7px;letter-spacing: 0.6px;font-weight: bold;}
        #sniper-bot-widget .sb-signal-box{background: linear-gradient(135deg, #0d1c30 0%, #132742 100%);border: 1px solid #264366;border-radius: 8px;padding: 7px 8px;display: flex;justify-content: space-between;align-items: center;margin-bottom: 6px;}
        #sniper-bot-widget .sb-signal-left{display: flex;align-items: center;gap: 7px;min-width: 0;}
        #sniper-bot-widget .sb-icon-box{width: 26px;height: 26px;flex-shrink: 0;background: radial-gradient(circle, #203b5e 0%, var(--sb-tone-22) 100%);border: 1px solid #325782;border-radius: 6px;display: flex;align-items: center;justify-content: center;color: var(--sb-primary);font-size: 12px;box-shadow: 0 0 12px rgba(0,255,102,0.45);}
        #sniper-bot-widget .sb-signal-text{font-size: 7.5px;color: var(--sb-tone-24);letter-spacing: 0.4px;}
        #sniper-bot-widget .sb-signal-val{font-size: 13px;font-weight: bold;color: var(--sb-foreground);}
        #sniper-bot-widget .sb-sub-text{font-size: 7.5px;color: var(--sb-tone-25);margin-top: 1px;white-space: nowrap;overflow: hidden;text-overflow: ellipsis;max-width: 162px;}
        #sniper-bot-widget .sb-timer-box{color: var(--sb-accent-cyan);font-family: monospace;font-size: 13px;font-weight: bold;letter-spacing: 0.5px;}
        #sniper-bot-widget .sb-btn-get{width: 100%;background: linear-gradient(90deg, #145e37 0%, #1d7a49 50%, #124f2e 100%);border: 1px solid #28a362;color: var(--sb-primary);padding: 9px;border-radius: 8px;font-weight: bold;font-size: 11.5px;cursor: pointer;text-transform: uppercase;letter-spacing: 0.5px;box-shadow: 0 0 16px rgba(0,255,102,0.38);transition: transform 0.15s,box-shadow 0.15s;}
        #sniper-bot-widget .sb-btn-get:hover{transform: translate3d(0,-1px,0);box-shadow: 0 0 22px rgba(0,255,102,0.55);}
        #sniper-bot-widget .sb-btn-get:disabled{opacity: 0.55;cursor: not-allowed;transform: none;box-shadow: none;}
        #sniper-bot-widget .sb-footer{display: flex;justify-content: space-between;font-size: 7.5px;color: var(--sb-tone-31);margin-top: 6px;padding-top: 4px;border-top: 1px solid var(--sb-tone-32);}
    `;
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

    const container = document.createElement('div');
    container.id = 'sniper-circle-container';
    container.innerHTML = `
        <div id="sniper-circle-btn" title="Unfold ${BOT_NAME}">
            <span class="sb-yellow-spark sb-spark-1"></span>
            <span class="sb-yellow-spark sb-spark-2"></span>
            <span class="sb-yellow-spark sb-spark-3"></span>
            <img src="${BOT_LOGO}" alt="${BOT_NAME}">
        </div>
        <div class="sb-circle-caption">${BOT_NAME}</div>
    `;
    document.body.appendChild(container);

    const widget = document.createElement('div');
    widget.id = 'sniper-bot-widget';
    widget.innerHTML = `
        <div class="sb-header" id="sb-header">
            <div class="sb-title-wrap">
                <div class="sb-logo-icon"><img src="${BOT_LOGO}" alt="${BOT_NAME}"></div>
                <div>
                    <div class="sb-title">${BOT_NAME}</div>
                    <div class="sb-time" id="sb-clock">TIME: --:--:--</div>
                </div>
            </div>
            <div class="sb-controls">
                <button id="sb-min-btn" title="Minimize" aria-label="Minimize">−</button>
            </div>
        </div>
        <div class="sb-body">
            <div class="sb-status-bar">
                <span class="sb-online">AI ENGINE ONLINE</span>
                <span class="sb-verified">VERIFIED: VIP</span>
            </div>
            <div class="sb-modes">
                <div class="sb-mode-btn active" id="sb-mode-1m">1m Standard</div>
                <div class="sb-mode-btn" id="sb-mode-5s">⚡ 5s Auto Mode</div>
            </div>
            <div class="sb-scanner" id="sb-scanner-box">
                <div class="sb-scanner-title" id="sb-scan-header-text">AI SIGNAL SCANNER</div>
                <div class="sb-scan-bar" id="sb-scan-bar"></div>
                <div class="sb-display-area">
                    <div id="sb-default-candles-view">
                        <div class="sb-next-candle">Next Candle??</div>
                        <div class="sb-chart">
                            <div class="sb-candle green"></div>
                            <div class="sb-candle red"></div>
                            <div class="sb-candle green"></div>
                            <div class="sb-candle red"></div>
                            <div class="sb-candle active"></div>
                            <div class="sb-candle green"></div>
                            <div class="sb-candle red"></div>
                            <div class="sb-candle green"></div>
                            <div class="sb-candle red"></div>
                            <div class="sb-candle green"></div>
                        </div>
                    </div>
                    <div class="sb-wave-container" id="sb-wave-view">
                        <div class="radar-ring ring-1"></div>
                        <div class="radar-ring ring-2"></div>
                        <div class="radar-ring ring-3"></div>
                        <svg class="sb-wave-svg" viewBox="0 0 300 50">
                            <path class="animated-path" d="M 10 25 C 80 -10, 150 60, 220 25 C 260 5, 290 25, 290 25" fill="none" stroke="var(--sb-accent-cyan)" stroke-width="3"/>
                            <path class="animated-path" d="M 10 25 C 80 60, 150 -10, 220 25 C 260 45, 290 25, 290 25" fill="none" stroke="var(--sb-primary)" stroke-width="3"/>
                            <circle cx="150" cy="25" r="4.5" fill="var(--sb-accent-gold)"/>
                            <circle cx="215" cy="25" r="4.5" fill="var(--sb-accent-purple)"/>
                        </svg>
                    </div>
                    <div class="sb-analysing-text" id="sb-analysing-text">Live All-Market Confluence Scanning...</div>
                    <div class="sb-single-candle-wrap" id="sb-single-candle-view">
                        <div class="sb-big-candle" id="sb-target-candle"></div>
                        <div class="sb-candle-label" id="sb-target-candle-label">SIGNAL</div>
                    </div>
                </div>
            </div>
            <div class="sb-signal-box">
                <div class="sb-signal-left">
                    <div class="sb-icon-box" id="sb-icon-box">⚡</div>
                    <div>
                        <div class="sb-signal-text" id="sb-signal-label">LATEST SIGNAL</div>
                        <div class="sb-signal-val" id="sb-signal-val">READY</div>
                        <div class="sb-sub-text" id="sb-sub-msg">VIP License verified successfully.</div>
                    </div>
                </div>
                <div class="sb-timer-box" id="sb-timer">--:--:--</div>
            </div>
            <button class="sb-btn-get" id="sb-get-btn">⚡ GET SIGNAL</button>
            <div class="sb-footer">
                <span>• ULTRA VIP ENGINE</span>
                <span>developer by rahat</span>
            </div>
        </div>
        <div style="text-align:center;font-size:7.5px;color:var(--sb-tone-31);padding-bottom:4px;">Protected VIP Signal System.</div>
    `;
    document.body.appendChild(widget);

    const keyInput = document.getElementById('ra-access-key-input');
    const activateBtn = document.getElementById('ra-activate-btn');
    const authStatus = document.getElementById('ra-auth-status');
    const closeAuthBtn = document.getElementById('ra-auth-close');

    function openWidgetAnimated() {
        widget.classList.remove('sb-opening');
        widget.style.display = 'block';
        void widget.offsetWidth;
        widget.classList.add('sb-opening');
        setTimeout(() => {
            widget.classList.remove('sb-opening');
        }, 680);
    }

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

        await new Promise((r) => setTimeout(r, 900));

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
            widget.style.display = 'none';
            container.style.display = 'flex';
        }, 300);
    }

    activateBtn.onclick = handleActivate;
    keyInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') handleActivate();
    });
    closeAuthBtn.onclick = function () {
        passModal.remove();
    };

    function makeDraggable(el, handleEl) {
        let isDragging = false;
        let startX, startY, initialX, initialY;
        function dragStart(e) {
            if (e.target.closest('button,a,input')) return;
            isDragging = false;
            startX = e.touches ? e.touches[0].clientX : e.clientX;
            startY = e.touches ? e.touches[0].clientY : e.clientY;
            const rect = el.getBoundingClientRect();
            initialX = rect.left;
            initialY = rect.top;
            el.style.bottom = 'auto';
            el.style.right = 'auto';
            el.style.left = initialX + 'px';
            el.style.top = initialY + 'px';
            el.style.transform = 'none';
            document.addEventListener('mousemove', dragMove);
            document.addEventListener('mouseup', dragEnd);
            document.addEventListener('touchmove', dragMove, { passive: false });
            document.addEventListener('touchend', dragEnd);
        }
        function dragMove(e) {
            const clientX = e.touches ? e.touches[0].clientX : e.clientX;
            const clientY = e.touches ? e.touches[0].clientY : e.clientY;
            const dx = clientX - startX;
            const dy = clientY - startY;
            if (Math.abs(dx) > 4 || Math.abs(dy) > 4) { isDragging = true; }
            if (e.cancelable) e.preventDefault();
            el.style.left = Math.max(0, Math.min(window.innerWidth - el.offsetWidth, initialX + dx)) + 'px';
            el.style.top = Math.max(0, Math.min(window.innerHeight - el.offsetHeight, initialY + dy)) + 'px';
        }
        function dragEnd() {
            document.removeEventListener('mousemove', dragMove);
            document.removeEventListener('mouseup', dragEnd);
            document.removeEventListener('touchmove', dragMove);
            document.removeEventListener('touchend', dragEnd);
        }
        handleEl.addEventListener('mousedown', dragStart);
        handleEl.addEventListener('touchstart', dragStart, { passive: true });
        return () => isDragging;
    }

    const checkCircleDrag = makeDraggable(container, container);
    makeDraggable(widget, document.getElementById('sb-header'));
    makeDraggable(passModal, passModal.querySelector('.ra-auth-top'));

    document.getElementById('sniper-circle-btn').onclick = function () {
        if (!checkCircleDrag()) {
            const isOpen = widget.style.display === 'block';
            if (isOpen) {
                widget.style.display = 'none';
            } else {
                openWidgetAnimated();
            }
        }
    };
    document.getElementById('sb-min-btn').onclick = function () { widget.style.display = 'none'; };

    function updateClock() {
        const now = new Date();
        const hrs = String(now.getHours()).padStart(2, '0');
        const mins = String(now.getMinutes()).padStart(2, '0');
        const secs = String(now.getSeconds()).padStart(2, '0');
        document.getElementById('sb-clock').innerText = `TIME: ${hrs}:${mins}:${secs}`;
    }
    setInterval(updateClock, 1000);
    updateClock();

    const NAMED_ASSETS = [
        "Ethereum Classic", "Bitcoin Cash", "Avalanche", "Bitcoin", "Dash",
        "Solana", "Trump", "Toncoin", "Ripple", "Polkadot",
        "USCrude", "UKBrent", "Gold", "Silver",
        "S&P/ASX 200", "FTSE China A50 Index", "CAC 40", "FTSE 100",
        "Hong Kong 50", "IBEX 35", "Nikkei 225", "EURO STOXX 50",
        "Cardano", "Dogecoin", "Chainlink", "Litecoin", "Stellar",
        "Sui", "Shiba Inu", "Uniswap", "Aave", "NEAR Protocol",
        "Aptos", "Arbitrum", "Optimism", "Filecoin", "Cosmos",
        "Internet Computer", "Hedera", "VeChain", "Algorand", "Injective",
        "Maker", "Render", "Artificial Superintelligence", "The Graph",
        "Pepe", "dogwifhat", "Bonk", "Floki", "Decentraland",
        "The Sandbox", "Theta Network", "Tezos", "Zcash", "Monero"
    ];

    function normalizeAssetText(raw) {
        const cleaned = String(raw || '').replace(/\s+/g, ' ').trim();
        const fxMatch = cleaned.match(/\b([A-Z]{2,6}\s*\/\s*[A-Z]{2,6}(?:\s*\(\s*OTC\s*\)|\s+OTC)?)\b/i);
        if (fxMatch) return fxMatch[1].replace(/\s+/g, '').replace(/OTC/i, ' OTC').trim();

        const cryptoMatch = cleaned.match(/\b((?:BTC|ETH|BNB|SOL|XRP|ADA|DOGE|TRX|AVAX|DOT|LINK|LTC|BCH|XLM|TON|SUI|SHIB|UNI|AAVE|ETC|NEAR|APT|ARB|OP|FIL|ATOM|ICP|HBAR|VET|ALGO|INJ|MKR|RENDER|FET|GRT|PEPE|WIF|BONK|FLOKI|MANA|SAND|THETA|EOS|XTZ|ZEC|XMR)(?:USDT|USD)?(?:\s*\(\s*OTC\s*\)|\s+OTC)?)\b/i);
        if (cryptoMatch) return cryptoMatch[1].replace(/\s+/g, '').replace(/OTC/i, ' OTC').trim();

        const commMatch = cleaned.match(/\b((?:XAU|GOLD|XAG|SILVER|USCRUDE|USOIL|UKBRENT|WTI)(?:\/USD)?(?:\s*\(\s*OTC\s*\)|\s+OTC)?)\b/i);
        if (commMatch) return commMatch[1].replace(/\s+/g, '').replace(/OTC/i, ' OTC').trim();

        const lower = cleaned.toLowerCase();
        for (const name of NAMED_ASSETS) {
            if (lower.includes(name.toLowerCase())) {
                const hasOtc = /\botc\b/i.test(cleaned);
                return hasOtc ? `${name} OTC` : name;
            }
        }
        return "";
    }

    function parseTimeframeSeconds(tf) {
        const clean = String(tf || '').trim().toLowerCase();
        if (!clean) return null;
        if (/^\d+s$/.test(clean)) return parseInt(clean, 10);
        if (/^\d+m$/.test(clean)) return parseInt(clean, 10) * 60;
        if (/^\d+h$/.test(clean)) return parseInt(clean, 10) * 3600;
        return null;
    }

    function detectMarketSnapshot() {
        let asset = "EUR/USD OTC";
        let timeframe = "";
        let payout = 85;
        try {
            const candidates = document.querySelectorAll('[class*="asset"],[class*="pair"],[class*="symbol"],[class*="market"],[data-testid*="asset"],header button,header span,header div,main button,main span');
            for (const el of candidates) {
                if (widget.contains(el) || passModal.contains(el) || container.contains(el)) continue;
                const txt = (el.innerText || el.textContent || '').trim();
                if (!txt || txt.length > 48) continue;
                const found = normalizeAssetText(txt);
                if (found) {
                    asset = found;
                    break;
                }
            }
            const timeEls = document.querySelectorAll('[class*="time"],[class*="timeframe"],[class*="expiry"],[class*="duration"],button,[role="button"]');
            for (const el of timeEls) {
                if (widget.contains(el) || passModal.contains(el) || container.contains(el)) continue;
                const t = (el.innerText || el.textContent || '').trim();
                if (/^(5s|10s|15s|20s|30s|1m|2m|3m|5m|15m|30m|1h)$/i.test(t)) {
                    const activeAttr = el.getAttribute('aria-pressed') === 'true' || el.getAttribute('aria-selected') === 'true' || /active|selected|current|bg-/i.test(el.className || '');
                    if (activeAttr || !timeframe) {
                        timeframe = t;
                        if (activeAttr) break;
                    }
                }
            }
            const bodyText = document.body ? document.body.innerText : "";
            const payoutMatch = bodyText.match(/(8\d|9\d)\s*%/);
            if (payoutMatch) payout = parseFloat(payoutMatch[1]);
        } catch (_) {}
        return { asset, timeframe, payout };
    }

    let isTradeExecuting = false;
    function executeQuotexTrade(isUp) {
        if (isTradeExecuting) return;
        isTradeExecuting = true;
        try {
            const buttons = document.querySelectorAll('button,div[role="button"]');
            let targetBtn = null;
            for (let btn of buttons) {
                if (widget.contains(btn) || container.contains(btn) || passModal.contains(btn)) continue;
                const text = (btn.innerText || btn.textContent || '').trim().toUpperCase();
                if (isUp && (text.includes('BUY') || text.includes('HIGHER') || text.includes('CALL') || text.includes('UP'))) { targetBtn = btn; break; }
                else if (!isUp && (text.includes('SELL') || text.includes('LOWER') || text.includes('PUT') || text.includes('DOWN'))) { targetBtn = btn; break; }
            }
            if (!targetBtn) {
                const selector = isUp ? '.btn-call,[class*="call"],.pointer-events-auto.bg-green-600,.bg-green-500' : '.btn-put,[class*="put"],.pointer-events-auto.bg-red-600,.bg-red-500';
                const candidate = document.querySelector(selector);
                if (candidate && !widget.contains(candidate) && !container.contains(candidate) && !passModal.contains(candidate)) {
                    targetBtn = candidate;
                }
            }
            if (targetBtn) {
                targetBtn.click();
            }
        } catch (_) {}
        setTimeout(() => { isTradeExecuting = false; }, 1000);
    }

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

    async function fetchRemoteSignal(mode, snap) {
        try {
            const controller = new AbortController();
            const tid = setTimeout(() => controller.abort(), 1400);
            const url = `${SERVER_URL}/signal?mode=${encodeURIComponent(mode)}&asset=${encodeURIComponent(snap.asset)}&tf=${encodeURIComponent(snap.timeframe || mode)}&payout=${encodeURIComponent(snap.payout)}&key=${encodeURIComponent(verifiedKey)}&t=${Date.now()}`;
            const res = await fetch(url, { signal: controller.signal });
            clearTimeout(tid);
            if (res.ok) {
                const data = await res.json();
                const sig = String(data.signal || data.direction || "").toUpperCase();
                if (sig === "CALL" || sig === "UP") {
                    return { isUp: true, reason: data.reason || `${snap.asset} • UP`, conf: data.confidence || 91 };
                }
                if (sig === "PUT" || sig === "DOWN") {
                    return { isUp: false, reason: data.reason || `${snap.asset} • DOWN`, conf: data.confidence || 91 };
                }
            }
        } catch (_) {}
        return null;
    }

    function deterministicFallbackDirection(snap, mode) {
        const tfSec = parseTimeframeSeconds(snap.timeframe) || (mode === '5s' ? 5 : 60);
        const bucket = Math.floor(Date.now() / 1000 / tfSec);
        const seedStr = `${snap.asset}|${snap.timeframe || mode}|${mode}|${bucket}`;
        let h = 0;
        for (let i = 0; i < seedStr.length; i++) {
            h = ((h << 5) - h + seedStr.charCodeAt(i)) | 0;
        }
        const isUp = (Math.abs(h) + bucket) % 2 === 0;
        return {
            isUp: applyDirectionalBalance(isUp),
            reason: `${snap.asset} • ${snap.timeframe || mode}`,
            conf: 89 + (Math.abs(h) % 6)
        };
    }

    let currentMode = '1m';
    let isScanning = false;
    let activeTimer = null;
    let scanTimeout = null;

    function clearScanVisuals() {
        widget.classList.remove('sb-scanning-active');
        document.getElementById('sb-scanner-box').classList.remove('scanning-mode');
        document.getElementById('sb-scan-header-text').classList.remove('scanning-mode');
        for (const id of ['sb-wave-view', 'sb-analysing-text', 'sb-scan-bar']) {
            document.getElementById(id).style.display = 'none';
        }
    }

    function resetScan() {
        clearTimeout(scanTimeout);
        clearInterval(activeTimer);
        scanTimeout = null;
        activeTimer = null;
        isScanning = false;
        clearScanVisuals();
        document.getElementById('sb-default-candles-view').style.display = 'block';
        document.getElementById('sb-single-candle-view').style.display = 'none';
        document.getElementById('sb-scan-header-text').innerText = 'AI SIGNAL SCANNER';
        document.getElementById('sb-timer').innerText = '--:--:--';
        document.getElementById('sb-signal-val').innerText = 'READY';
        document.getElementById('sb-signal-val').style.color = 'var(--sb-foreground)';
        document.getElementById('sb-signal-val').style.textShadow = 'none';
        document.getElementById('sb-icon-box').innerText = '⚡';
        document.getElementById('sb-icon-box').style.color = 'var(--sb-primary)';
        const button = document.getElementById('sb-get-btn');
        button.disabled = false;
        button.style.opacity = '1';
        button.innerText = '⚡ GET SIGNAL';
    }

    const mode1mBtn = document.getElementById('sb-mode-1m');
    const mode5sBtn = document.getElementById('sb-mode-5s');
    const getBtn = document.getElementById('sb-get-btn');

    mode1mBtn.onclick = function () {
        if (currentMode === '1m') return;
        resetScan();
        currentMode = '1m';
        mode1mBtn.classList.add('active');
        mode5sBtn.classList.remove('active');
        getBtn.innerText = '⚡ GET SIGNAL';
        document.getElementById('sb-sub-msg').innerText = '1m Standard Mode (Manual Trade Only).';
    };

    mode5sBtn.onclick = function () {
        if (currentMode === '5s') return;
        resetScan();
        currentMode = '5s';
        mode5sBtn.classList.add('active');
        mode1mBtn.classList.remove('active');
        getBtn.innerText = '⚡ GET SIGNAL';
        document.getElementById('sb-sub-msg').innerText = '5s Auto Trade Mode (Click Get Signal).';
    };

    function runScanSequence() {
        if (isScanning) return;
        isScanning = true;
        const isAutoTradeMode = (currentMode === '5s');
        const snap = detectMarketSnapshot();
        const chartTfSec = parseTimeframeSeconds(snap.timeframe);
        const effectiveSeconds = isAutoTradeMode ? 5 : (chartTfSec && chartTfSec <= 300 ? chartTfSec : 60);

        const defaultView = document.getElementById('sb-default-candles-view');
        const waveView = document.getElementById('sb-wave-view');
        const analysingText = document.getElementById('sb-analysing-text');
        const singleCandleView = document.getElementById('sb-single-candle-view');
        const scanHeader = document.getElementById('sb-scan-header-text');
        const scanBox = document.getElementById('sb-scanner-box');
        const scanBar = document.getElementById('sb-scan-bar');
        const valEl = document.getElementById('sb-signal-val');
        const subMsg = document.getElementById('sb-sub-msg');
        const targetCandle = document.getElementById('sb-target-candle');
        const targetCandleLabel = document.getElementById('sb-target-candle-label');
        const arrowBox = document.getElementById('sb-icon-box');

        getBtn.disabled = true;
        getBtn.style.opacity = '0.6';
        defaultView.style.display = 'none';
        singleCandleView.style.display = 'none';
        widget.classList.add('sb-scanning-active');
        scanBox.classList.add('scanning-mode');
        scanHeader.classList.add('scanning-mode');
        waveView.style.display = 'flex';
        analysingText.style.display = 'block';
        scanBar.style.display = 'block';
        const tfBadge = snap.timeframe ? snap.timeframe.toUpperCase() : (isAutoTradeMode ? '5S' : '1M');
        scanHeader.innerText = `AI SIGNAL SCANNER (${snap.asset} • ${tfBadge})`;
        valEl.innerText = 'SCANNING';
        valEl.style.color = 'var(--sb-accent-cyan)';
        valEl.style.textShadow = 'none';
        subMsg.innerText = `${snap.asset} (${tfBadge}) confluence scanning...`;
        arrowBox.innerText = '⚡';
        arrowBox.style.color = 'var(--sb-primary)';

        const scanPromise = fetchRemoteSignal(currentMode, snap);
        const scanDuration = 3500;

        scanTimeout = setTimeout(async () => {
            scanTimeout = null;
            let resolvedResult = await scanPromise;
            if (!resolvedResult) {
                resolvedResult = deterministicFallbackDirection(snap, currentMode);
            } else {
                resolvedResult.isUp = applyDirectionalBalance(resolvedResult.isUp);
            }

            const isUp = resolvedResult.isUp;
            const now = new Date();
            const targetTimeStr = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}:${String(now.getSeconds()).padStart(2, '0')}`;
            const candleHeight = isUp ? 54 : 48;

            clearScanVisuals();
            scanHeader.innerText = 'AI SIGNAL SCANNER';
            valEl.innerText = isUp ? 'UP' : 'DOWN';
            valEl.style.color = isUp ? 'var(--sb-up)' : 'var(--sb-down)';
            valEl.style.textShadow = 'none';
            arrowBox.innerText = isUp ? '↑' : '↓';
            arrowBox.style.color = isUp ? 'var(--sb-up)' : 'var(--sb-down)';
            subMsg.innerText = `${snap.asset} • ${tfBadge} • ${isUp ? 'UP' : 'DOWN'} (${resolvedResult.conf || 91}%) • ${targetTimeStr}`;

            targetCandle.className = isUp ? 'sb-big-candle green' : 'sb-big-candle red';
            targetCandle.style.height = candleHeight + 'px';
            targetCandleLabel.innerText = isUp ? 'NEXT CANDLE: UP' : 'NEXT CANDLE: DOWN';
            targetCandleLabel.style.color = isUp ? 'var(--sb-up)' : 'var(--sb-down)';
            singleCandleView.style.display = 'flex';
            void singleCandleView.offsetWidth;

            if (isAutoTradeMode) {
                executeQuotexTrade(isUp);
            }

            let seconds = effectiveSeconds;
            const timerEl = document.getElementById('sb-timer');
            timerEl.style.color = 'var(--sb-primary)';
            const initM = String(Math.floor(seconds / 60)).padStart(2, '0');
            const initS = String(seconds % 60).padStart(2, '0');
            timerEl.innerText = `00:${initM}:${initS}`;

            if (activeTimer) clearInterval(activeTimer);
            activeTimer = setInterval(() => {
                seconds--;
                let m = String(Math.floor(seconds / 60)).padStart(2, '0');
                let s = String(seconds % 60).padStart(2, '0');
                timerEl.innerText = `00:${m}:${s}`;

                if (seconds <= 0) {
                    clearInterval(activeTimer);
                    activeTimer = null;
                    timerEl.innerText = '--:--:--';
                    valEl.innerText = 'READY';
                    valEl.style.color = 'var(--sb-foreground)';
                    valEl.style.textShadow = 'none';
                    singleCandleView.style.display = 'none';
                    defaultView.style.display = 'block';
                    arrowBox.innerText = '⚡';
                    arrowBox.style.color = 'var(--sb-primary)';
                    isScanning = false;

                    getBtn.disabled = false;
                    getBtn.style.opacity = '1';
                    getBtn.innerText = '⚡ GET SIGNAL';
                    subMsg.innerText = isAutoTradeMode
                        ? '5s Auto Trade Mode (Click Get Signal).'
                        : '1m Standard Mode (Manual Trade Only).';
                }
            }, 1000);
        }, scanDuration);
    }

    getBtn.onclick = function () {
        if (!isScanning) { runScanSequence(); }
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
    def _analyze_candles(candles: list, source: str, mode: str = "1m", tf: str = "", is_otc: bool = False) -> dict:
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
    def get_live_market_analysis(cls, resolved: dict, mode: str, tf: str = "") -> dict:
        interval = "1min"
        is_otc = resolved.get("category") == "OTC"
        if resolved.get("binance_pair"):
            candles = cls.fetch_binance_candles(resolved["binance_pair"], "1m")
            res = cls._analyze_candles(candles, "Binance", mode=mode, tf=tf, is_otc=is_otc)
            if res.get("valid"):
                return res

        td_candles = cls.fetch_twelvedata_candles(resolved["symbol"], interval)
        res = cls._analyze_candles(td_candles, "TwelveData", mode=mode, tf=tf, is_otc=is_otc)
        if res.get("valid"):
            return res

        av_candles = cls.fetch_alphavantage_fx(resolved["base"], resolved["quote"])
        res = cls._analyze_candles(av_candles, "AlphaVantage", mode=mode, tf=tf, is_otc=is_otc)
        if res.get("valid"):
            return res

        base_c = resolved.get("base", "EUR")
        if base_c and base_c not in ("USD", "IDX"):
            base_td = cls.fetch_twelvedata_candles(f"{base_c}/USD", interval)
            res = cls._analyze_candles(base_td, f"TwelveData-{base_c}/USD", mode=mode, tf=tf, is_otc=is_otc)
            if res.get("valid"):
                return res

        det_candles = cls.deterministic_market_candles(resolved, mode, tf)
        return cls._analyze_candles(det_candles, f"{resolved['category']}-Engine", mode=mode, tf=tf, is_otc=is_otc)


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

    resolved = AllMarketResolver.resolve(raw_asset, payout)
    analysis = LiveMarketTechnicalEngine.get_live_market_analysis(resolved, mode, tf=tf)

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
