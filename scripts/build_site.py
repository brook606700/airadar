#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 實戰情報站（GitHub Pages 靜態網站）產生器。
讀 data/articles.json（含完整做法、注意事項與 Prompt）與 data/digest.json，產出整個網站：
index.html、article/*.html、category/*.html、agent/*.html、daily.html、subscribe.html、
covers/*.svg、feed.xml、sitemap.xml、robots.txt。
跑法：python3 scripts/build_site.py   （在 repo 根目錄）
"""
import json
import os
import colorsys
import re
import sys
import urllib.parse
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape as esc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_NAME = 'AI 實戰情報站'
SITE_TAGLINE = 'AI 實戰技能與 Prompt 情報站'
SITE_URL = os.environ.get('SITE_URL', 'https://brook606700.github.io/airadar').rstrip('/')
SLOGAN = '每日進步 1%'

CATEGORIES = [
    ('money', '省錢與補助', 'MONEY', '訂閱、帳單、補助與省錢', '#1F8A5B', '#145F3E', '財'),
    ('life', '生活家務', 'LIFE', '居家、家務與日常生活', '#C2572B', '#8A3A1A', '家'),
    ('shopping', '購物與代辦', 'SHOPPING', '比價、找便宜與代辦', '#B0761B', '#7C5210', '購'),
    ('travel', '旅遊與訂位', 'TRAVEL', '行程、機票、訂房與訂位', '#1C7A9C', '#11536B', '旅'),
    ('operations', '工作與營運', 'OPERATIONS', '日常工作、團隊流程與營運', '#3E5BC4', '#2A3F8C', '營'),
    ('growth', '業務、行銷與客服', 'GROWTH', '開發客戶、行銷與客服', '#8B3FB5', '#5E287F', '銷'),
    ('research', '研究與知識', 'RESEARCH', '整理資料、研究與學習', '#4B6B7A', '#314A56', '研'),
    ('creative', '內容與創作', 'CREATIVE', '寫作、影音、設計與創作', '#C63F7E', '#8C2957', '創'),
    ('software', '軟體與開發', 'SOFTWARE', '寫程式、測試與系統維運', '#2F5BA8', '#1F3E75', '軟'),
    ('games', '遊戲與模擬', 'GAMES', '遊戲、模擬與娛樂', '#B23A56', '#7C2439', '遊'),
    ('science', '安全、科學與硬體', 'SCIENCE', '安全檢查、科學與硬體裝置', '#2E7D6B', '#1E5649', '科'),
]
CAT = {k: {'key': k, 'label': l, 'en': e, 'blurb': b, 'c1': c1, 'c2': c2, 'mark': mk} for k, l, e, b, c1, c2, mk in CATEGORIES}
CAT['other'] = {'key': 'other', 'label': '其他', 'en': 'OTHER', 'blurb': '其他實戰案例', 'c1': '#5B6470', 'c2': '#3D444D', 'mark': '其'}

TASKS = [
    ('content', '寫貼文、做內容', '社群貼文、影音腳本、設計與創作', 'creative'),
    ('growth', '找客戶、回客服', '開發名單、行銷與客服回覆', 'growth'),
    ('ops', '把重複工作自動化', 'Email、報表、流程與營運', 'operations'),
    ('shopping', '比價、找便宜', '購物、機票、訂房與代辦', 'shopping'),
    ('travel', '規劃旅遊與訂位', '行程、訂房、訂餐廳', 'travel'),
    ('software', '寫程式、建網站', '做工具、測試與系統維運', 'software'),
    ('money', '省錢與查補助', '訂閱、帳單、補助與理財', 'money'),
    ('research', '整理資料與研究', '查資料、做報告與學習', 'research'),
]

PACKS = [
    {
        'slug': 'muse-start',
        'title': 'Muse 新手 5 步：從邀請碼到自動化',
        'kicker': 'MUSE STARTER PACK',
        'blurb': '第一次用 Muse 就上手：邀請碼、隱私設定、靈魂設定、Prompt 公式，到每天自動跑晨間簡報。',
        'slugs': ['muse-newbie-guide-invite-token-skills-spaces', 'muse-soul-setup-turn-meta-muse-into-a-taiwan-assistant', 'muse-prompt-formula-goal-example-limit-checkpoint', 'muse-morning-brief-calendar-email-tasks', 'muse-network-friends-colleagues-collaborate'],
    },
    {
        'slug': 'muse-growth',
        'title': 'Muse 自媒體與社群自動化',
        'kicker': 'MUSE GROWTH PACK',
        'blurb': '用 Muse 設定 IG 留言 +1 自動私訊、每天海巡 Threads、整理收藏景點，讓社群經營不再靠手動。',
        'slugs': ['muse-instagram-comment-plus-one-auto-dm', 'muse-patrol-threads-five-rounds-4-prompts', 'muse-threads-patrol-200-posts-human-review', 'muse-ig-saved-posts-to-travel-itinerary'],
    },
    {
        'slug': 'claude-code-builder',
        'title': 'Claude Code 打造內容與產品',
        'kicker': 'CLAUDE CODE BUILDER PACK',
        'blurb': '從一句話做 Reel、寫規格做原型，到用 MCP 管收件匣與日曆，看 Claude Code 怎麼把想法做成可用的東西。',
        'slugs': ['claude-code-reel-kit-one-line-video', 'ex-claude-code-engineer-five-step-spec-html-prototype', 'handle-inbox-and-calendar-work-through-one-mcp', 'build-a-restaurant-ops-platform-instead-of-buying-five-apps'],
    },
    {
        'slug': 'email-automation',
        'title': 'Email 與客服自動化',
        'kicker': 'EMAIL AUTOMATION PACK',
        'blurb': '用 n8n 與 AI Agent 分類信件、回覆客服、抽出 PDF 資料，把每天重複的信件處理交給流程。',
        'slugs': ['classify-and-handle-email-across-six-accounts', 'route-emails-to-four-specialized-agents', 'answer-customer-emails-from-a-company-knowledge-base', 'extract-pdf-data-from-emails-into-a-crm-and-draft-replies'],
    },
]

AGENTS = {
    'grok-bot': 'Grok Bot', 'claude-code': 'Claude Code', 'claude': 'Claude', 'openclaw': 'OpenClaw',
    'codex': 'Codex', 'n8n': 'n8n', 'chatgpt': 'ChatGPT', 'chatgpt-agent': 'ChatGPT Agent',
    'claude-cowork': 'Claude Cowork', 'meta-muse': 'Meta Muse', 'gemini': 'Gemini', 'cursor': 'Cursor',
    'hermes-agent': 'Hermes Agent', 'manus': 'Manus', 'replit-agent': 'Replit Agent',
    'perplexity-comet': 'Perplexity Comet', 'dots': 'Dots', 'claude-in-chrome': 'Claude in Chrome',
    'devin': 'Devin', 'github-copilot': 'GitHub Copilot', 'operator': 'Operator', 'make': 'Make',
    'lindy': 'Lindy', 'zapier-agents': 'Zapier Agents', 'claude-computer-use': 'Claude computer use',
    'alexa-plus': 'Alexa+', 'microsoft-scout': 'Microsoft Scout', 'elyx': 'Elyx', 'layerpx': 'LayerPx', 'koji': 'Koji', 'revolte': 'Revolte', 'filament': 'Filament', 'inflow-ai': 'Inflow AI', 'needlevox': 'NeedleVox', 'hue': 'Hue', 'other': '其他自訂 Agent',
}

# 分類代表圖示（inline SVG，24x24，stroke 用 currentColor）
ICONS = {
    'money': '<circle cx="12" cy="12" r="9"/><path d="M12 7v10"/><path d="M15 9.4c-.5-.9-1.5-1.4-3-1.4-1.7 0-3 .9-3 2.1 0 1.3 1.3 1.9 3 2.3 1.7.4 3 1 3 2.3 0 1.2-1.3 2.1-3 2.1-1.5 0-2.5-.5-3-1.4"/>',
    'life': '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M9.5 21v-6h5v6"/>',
    'shopping': '<path d="M6 8h12l1 13H5L6 8z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>',
    'travel': '<path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z"/>',
    'operations': '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><path d="M3 13h18"/>',
    'growth': '<path d="M3 11v2l12 6V5L3 11z"/><path d="M15 8c2 0 4 1.5 4 4s-2 4-4 4"/><path d="M7 14v4"/>',
    'research': '<path d="M12 6C10 4.5 7 4 4 4.5v14C7 18 10 18.5 12 20c2-1.5 5-2 8-1.5v-14C17 4 14 4.5 12 6z"/><path d="M12 6v14"/>',
    'creative': '<path d="M12 3a9 9 0 1 0 0 18c1.5 0 2-1 2-2s-.5-1.8-.5-2.5c0-1 .8-1.5 2-1.5H18a3 3 0 0 0 3-3c0-5-4-9-9-9z"/><circle cx="8" cy="11" r="1"/><circle cx="12" cy="8" r="1"/><circle cx="16" cy="11" r="1"/>',
    'software': '<path d="M8 8 4 12l4 4"/><path d="m16 8 4 4-4 4"/><path d="m13.5 6-3 12"/>',
    'games': '<rect x="2" y="7" width="20" height="10" rx="5"/><path d="M7 10v4M5 12h4"/><circle cx="16" cy="11" r="1"/><circle cx="18.5" cy="13.5" r="1"/>',
    'science': '<path d="M9 3h6"/><path d="M10 3v6l-5 9a2 2 0 0 0 1.8 3h10.4A2 2 0 0 0 19 18l-5-9V3"/><path d="M7.5 15h9"/>',
    'other': '<path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8L12 3z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15z"/>',
}


SYMBOLS = {
    'spark': '<path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8L12 3z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15z"/>',
    'bot': '<rect x="4" y="8" width="16" height="11" rx="3"/><path d="M12 4v4"/><circle cx="9" cy="13" r="1"/><circle cx="15" cy="13" r="1"/><path d="M9 17h6"/>',
    'social': '<rect x="5" y="5" width="14" height="14" rx="4"/><circle cx="12" cy="12" r="3"/><circle cx="17" cy="7" r="1"/>',
    'chat': '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/>',
    'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    'code': '<path d="M8 8 4 12l4 4"/><path d="m16 8 4 4-4 4"/><path d="m13.5 6-3 12"/>',
    'table': '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M3 14h18M9 4v16M15 4v16"/>',
    'shield': '<path d="M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6z"/><path d="m9 12 2 2 4-4"/>',
    'cube': '<path d="m12 3 8 4.5v9L12 21l-8-4.5v-9z"/><path d="m4 7.5 8 4.5 8-4.5M12 12v9"/>',
    'voice': '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
    'plane': '<path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z"/>',
    'cart': '<path d="M6 8h12l1 13H5L6 8z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>',
    'game': '<rect x="2" y="7" width="20" height="10" rx="5"/><path d="M7 10v4M5 12h4"/><circle cx="16" cy="11" r="1"/><circle cx="18.5" cy="13.5" r="1"/>',
    'video': '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="m10 9 5 3-5 3z"/>',
    'money': '<circle cx="12" cy="12" r="9"/><path d="M12 7v10M15 9.5c-.5-.8-1.5-1.2-3-1.2-1.7 0-3 .8-3 2s1.3 1.8 3 2.2 3 1 3 2.2-1.3 2-3 2c-1.5 0-2.5-.4-3-1.2"/>',
    'data': '<path d="M4 19V5M4 19h16"/><path d="M8 15v-4M12 15V8M16 15v-6"/>',
    'doc': '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
    'pen': '<path d="M4 20h4L20 8l-4-4L4 16z"/><path d="m13 7 4 4"/>',
    'target': '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r="1"/>',
    'gear': '<circle cx="12" cy="12" r="3"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4"/>',
    'book': '<path d="M12 6C10 4.5 7 4 4 4.5v14C7 18 10 18.5 12 20c2-1.5 5-2 8-1.5v-14C17 4 14 4.5 12 6z"/><path d="M12 6v14"/>',
}


def stable_hash(text):
    h = 0
    for i, ch in enumerate(str(text)):
        h = (h * 131 + ord(ch) + i * 17) % 1000003
    return h


def shift_hex(hexcolor, dh=0.0, ds=1.0, dv=1.0):
    hx = hexcolor.lstrip('#')
    r, g, b = (int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    h = (h + dh) % 1.0
    s = max(0.0, min(1.0, s * ds))
    v = max(0.0, min(1.0, v * dv))
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return '#%02X%02X%02X' % (round(r * 255), round(g * 255), round(b * 255))


def palette_of(a):
    c = cat_of(a.get('category'))
    h = stable_hash((a.get('slug', '') or '') + '|' + (a.get('title', '') or ''))
    dh = ((h % 7) - 3) * 0.012
    dv = (-0.08, 0.0, 0.08)[(h // 7) % 3]
    c1 = shift_hex(c['c1'], dh, 1.0, 1.0 + dv)
    c2 = shift_hex(c['c2'], dh, 1.0, 1.0 + dv * 0.6)
    return c1, c2


def cover_style_for(a):
    c1, c2 = palette_of(a)
    return f'background:linear-gradient(135deg, {c1}, {c2})'


def pick_symbol(a):
    title = str(a.get('title', '')).lower()
    text = ' '.join(str(a.get(k, '')) for k in ('title', 'summary', 'slug', 'what', 'agent')).lower()
    rules = [
        (r'漏洞|資安|security|\bcve\b|安全', 'shield'),
        (r'excel|表格|spreadsheet|試算表|報表|資料清理|清理', 'table'),
        (r'email|e-mail|gmail|收件|信件|客服|\binbox\b|寄信|daily-email', 'mail'),
        (r'3d|cad|機械|blender|人頭|模型', 'cube'),
        (r'語音|voice|dictation|口述|電話|\bcall\b|phone', 'voice'),
        (r'\bib\b|instagram|threads|社群|貼文|自媒|reel|短影音|影音|影片|留言', 'video'),
        (r'network|協作|群組|對話|同事|朋友|\bslack\b|\bline\b|訪談|訪問', 'chat'),
        (r'旅遊|行程|機票|訂房|旅行|hotel|flight|trip', 'plane'),
        (r'購物|比價|降價|商品|購物車|price', 'cart'),
        (r'遊戲|\bgame\b|賽車|fantasy', 'game'),
        (r'程式|程式碼|\bcode\b|\brepo\b|github|spring|開發|網站|\bapp\b|\bapi\b|\bmcp\b|claude code|前端|測試|設計稿', 'code'),
        (r'面試|履歷|簡報|文件|筆記|報告|申請|自介', 'doc'),
        (r'計畫|專案|任務|待辦|規劃', 'target'),
        (r'研究|論文|學習|閱讀|整理', 'book'),
        (r'muse|\bagent\b|代理|自動化|workflow', 'spark'),
        (r'錢|理財|補助|信用卡|訂閱|省錢|費用|發票', 'money'),
        (r'設計|寫作|內容|創作|畫|音樂', 'pen'),
        (r'客戶|行銷|業務|成長|談判|銷售', 'target'),
    ]
    for scope in (title, text):
        for pat, sym in rules:
            if re.search(pat, scope):
                return sym
    fallback = {'money': 'money', 'life': 'spark', 'shopping': 'cart', 'travel': 'plane', 'operations': 'gear',
                'growth': 'target', 'research': 'book', 'creative': 'pen', 'software': 'code', 'games': 'game', 'science': 'shield'}
    return fallback.get(a.get('category'), 'spark')

def symbol_svg(key, cls='ai-radar-cover-symbol'):
    body = SYMBOLS.get(key) or ICONS['other']
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>')


def pattern_svg(a, cls='ai-radar-cover-pattern'):
    v = stable_hash((a.get('slug', '') or '') + 'pattern') % 6
    if v == 0:
        shapes = ''.join(f'<circle cx="330" cy="46" r="{r}" fill="none" stroke="currentColor" stroke-width="1.6"/>' for r in (36, 78, 122, 168))
    elif v == 1:
        shapes = ''.join(f'<path d="M{x} 0 L{x + 140} 240" stroke="currentColor" stroke-width="1.4"/>' for x in range(-20, 360, 46))
    elif v == 2:
        shapes = ''.join(f'<circle cx="{x}" cy="{y}" r="2.2" fill="currentColor"/>' for x in range(20, 400, 30) for y in range(20, 240, 30))
    elif v == 3:
        shapes = ''.join(f'<path d="M0 {y} C90 {y - 34}, 170 {y + 34}, 260 {y} S420 {y - 24}, 460 {y}" fill="none" stroke="currentColor" stroke-width="1.6"/>' for y in (42, 104, 166, 228))
    elif v == 4:
        shapes = ''.join(f'<rect x="{x}" y="{y}" width="74" height="74" rx="16" fill="currentColor" opacity="0.55"/>' for x, y in ((24, 24), (128, 92), (248, 18), (332, 132)))
    else:
        pts = [(30, 190), (110, 70), (210, 140), (300, 40), (372, 118), (260, 220)]
        shapes = ''.join(f'<path d="M{pts[i][0]} {pts[i][1]} L{pts[i + 1][0]} {pts[i + 1][1]}" stroke="currentColor" stroke-width="1.4"/>' for i in range(len(pts) - 1))
        shapes += ''.join(f'<circle cx="{x}" cy="{y}" r="4" fill="currentColor"/>' for x, y in pts)
    return f'<svg class="{cls}" viewBox="0 0 400 240" preserveAspectRatio="none" aria-hidden="true">{shapes}</svg>'


TASK_ICONS = {'content': 'pen', 'growth': 'target', 'ops': 'gear', 'shopping': 'cart', 'travel': 'plane', 'software': 'code', 'money': 'money', 'research': 'book'}
PACK_ICONS = {'muse-start': 'spark', 'muse-growth': 'social', 'claude-code-builder': 'code', 'email-automation': 'mail'}


def cat_icon(key, cls):
    body = ICONS.get(key) or ICONS['other']
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{body}</svg>')


def cat_of(key):
    return CAT.get(key) or CAT['other']


def agent_label(key):
    return AGENTS.get(key) or key or '其他自訂 Agent'


def fmt_date(d):
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})', d or '')
    return f'{int(m.group(2))} 月 {int(m.group(3))} 日' if m else (d or '')


def is_featured(a):
    return str(a.get('featured', '')).strip().lower() in ('1', 'true', 'yes')


def has_full(a):
    return any((a.get(k) or '').strip() for k in ('what', 'how', 'worth', 'prompt'))


def clip(s, n):
    s = re.sub(r'\s+', ' ', (s or '')).strip()
    return s[:n] + '…' if len(s) > n else s


def paras(text):
    return ''.join(f'<p class="ai-radar-para">{esc(p.strip())}</p>' for p in re.split(r'\n+', text or '') if p.strip())


def prompt_box(prompt, prompt_en, uid):
    zh = (
        '<div class="ai-radar-prompt">'
        '<div class="ai-radar-prompt-head"><span class="ai-radar-prompt-label">關鍵 Prompt · 繁體中文版</span>'
        f'<button type="button" class="ai-radar-copy-btn" data-ar-copy="prompt-{uid}">複製 Prompt</button></div>'
        f'<pre class="ai-radar-prompt-body" id="prompt-{uid}">{esc(prompt)}</pre>'
        '</div>'
    )
    en = ''
    if prompt_en:
        en = (
            '<details class="ai-radar-details">'
            '<summary class="ai-radar-details-summary">看英文原文 Prompt</summary>'
            '<div class="ai-radar-prompt ai-radar-prompt-en">'
            f'<pre class="ai-radar-prompt-body" id="prompt-en-{uid}">{esc(prompt_en)}</pre>'
            '</div></details>'
        )
    return zh + en


def subscribe_form(large=True):
    btn_cls = 'ai-radar-btn ai-radar-btn-primary' + (' ai-radar-btn-lg' if large else '')
    return (
        '<form class="ai-radar-email-form js-ar-subscribe" data-ar-subscribe-form novalidate>'
        '<input class="ai-radar-input" type="email" name="email" required placeholder="輸入你的 Email" '
        'autocomplete="email" aria-label="你的 Email" maxlength="254">'
        '<input class="ai-radar-input" type="email" name="email2" required placeholder="再輸入一次 Email 確認" '
        'autocomplete="email" aria-label="再輸入一次 Email 確認" maxlength="254">'
        '<input class="ai-radar-hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">'
        f'<button type="submit" class="{btn_cls}">免費訂閱電子報</button>'
        '</form>'
        '<p class="ai-radar-form-msg" data-ar-form-msg style="display:none"></p>'
    )


def read_json(name, default):
    p = os.path.join(ROOT, 'data', name)
    if not os.path.exists(p):
        return default
    with open(p, 'r', encoding='utf-8') as f:
        return json.load(f)


def write(rel, text):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(text)


def taskgrid_html(cat_count):
    items = []
    for key, title, blurb, cat_key in TASKS:
        c = cat_of(cat_key)
        n = cat_count.get(cat_key, 0)
        items.append(
            '<a class="ai-radar-taskcard" href="category/' + cat_key + '.html">'
            '<span class="ai-radar-taskcard-icon" style="background:linear-gradient(135deg, ' + c["c1"] + ', ' + c["c2"] + ')">' + symbol_svg(TASK_ICONS.get(key, cat_key), "ai-radar-catcard-glyph") + '</span>'
            '<span class="ai-radar-taskcard-body"><span class="ai-radar-taskcard-kicker">' + str(n) + ' 則案例</span>'
            '<span class="ai-radar-taskcard-title">' + esc(title) + '</span>'
            '<span class="ai-radar-taskcard-blurb">' + esc(blurb) + '</span></span>'
            '<span class="ai-radar-taskcard-arrow" aria-hidden="true">→</span></a>'
        )
    return (
        '<section class="ai-radar-tasks" id="tasks">'
        '<div class="ai-radar-section-head"><h2 class="ai-radar-h2">我想用 AI 做…</h2>'
        '<span class="ai-radar-section-sub">從任務找案例，不用先懂工具</span></div>'
        '<div class="ai-radar-taskgrid">' + ''.join(items) + '</div>'
        '</section>'
    )


def benchmark_main(articles):
    rows = [
        ('TheAI 學院', '台灣', '7,100+ 工具、69 分類、386 任務入口、21 種語言', '工具目錄最完整；每日更新；永久刊登 NT$15,000；有 Prompt 庫、排行榜、任務入口', '學它的任務入口、SEO 分類架構、每日更新節奏與 B2B 刊登模式'),
        ('WaytoAGI', '中國', '約 1,145 工具、153 份模型檔案、4 種語言', '每日精選 6–8 篇；知識庫＋共學社群；直播、線下聚會與賽事', '學它的每日高頻更新、內容深度與社群經營'),
        ('Prompts AI 指令庫', '台灣', '1,790 組指令、17 用途、25 身份、39 台灣場景、6 模型', '繁中 Prompt 產品化；三模型實測；每週新增 40+（站方標示）；週電子報', '學它把 Prompt 做成可搜尋、可分類、可訂閱的產品'),
        ('AgentAI 智庫', '台灣', '800+ AI 應用、每日一篇（站方標示）', '食譜式教學、可複製 Prompt、分類與電子報；但列表最新停在 6 月底', '學它的食譜格式；以它的停更為戒，不靠單一來源'),
        ('AI Agents Directory', '國際', '4,117 agents、3,004 skills', 'Daily Brief、排行榜、Newsletter、Podcast、付費曝光刊登', '學它的目錄結構、排行榜與電子報變現'),
        ('500 AI Agents Projects／AI郵報', '國際／台灣', '500+ 開源專案、GitHub 約 39.7k 星', '依產業與商業職能分類；單一爆款選題寫成長文＋SEO＋電子報導流', '學它用「場景」分類，以及把一個熱門主題做成完整專題'),
    ]
    trs = ''.join(
        '<tr><td><strong>' + esc(name) + '</strong><span class="ai-radar-bm-region">' + esc(region) + '</span></td>'
        '<td>' + esc(scale) + '</td><td>' + esc(good) + '</td><td>' + esc(learn) + '</td></tr>'
        for name, region, scale, good, learn in rows
    )
    diffs = [
        ('01', '實戰案例，不是工具規格', 'TheAI 回答「有哪些工具」；我們回答「有人用這個工具做了什麼、怎麼做、結果如何」。每一篇都有來源與可執行步驟。'),
        ('02', 'Prompt 直接綁定案例', '不是另外搬一份提示詞大全，而是每個案例都附上做出成果的關鍵 Prompt；訂閱後可直接複製。'),
        ('03', '新玩法更新更快', 'Muse、Claude Code、IG 留言 +1 自動私訊、多個 Muse 分工分攤額度——工具目錄來不及收的即時玩法，我們優先追。'),
        ('04', '繁中、台灣場景、照著做', '用台灣讀者的情境、語言與預算整理，從 Threads、IG、X、Reddit、YouTube 的真實分享萃取，不是翻譯國外文章。'),
        ('05', '每日精選＋電子報資產', '每日挑 3–5 則最值得看的案例，透過電子報與社群分享累積訂閱者，再往下接會員、贊助與合作。'),
    ]
    diff_html = ''.join(
        '<div class="ai-radar-diffcard"><div class="ai-radar-diffcard-num">' + esc(num) + '</div>'
        '<h3>' + esc(title) + '</h3><p>' + esc(body) + '</p></div>'
        for num, title, body in diffs
    )
    return (
        '<div class="ai-radar-main-inner ai-radar-benchmark">'
        '<header class="ai-radar-page-head">'
        '<div class="ai-radar-section-kicker">BENCHMARK & POSITIONING</div>'
        '<h1 class="ai-radar-h1">對標與差異化</h1>'
        '<p class="ai-radar-lead">我們研究了國內外做得好的 AI 內容站。結論是：不當另一個「AI 工具大全」，而是做一個以真實案例、完整做法與可複製 Prompt 為核心的 <strong>' + SITE_TAGLINE + '</strong>。</p>'
        '<div class="ai-radar-stats"><span class="ai-radar-stat">研究日期：2026-12-22</span><span class="ai-radar-stat">目前收錄 <strong>' + str(len(articles)) + '</strong> 則實戰案例</span><span class="ai-radar-stat">每日更新</span></div>'
        '</header>'
        '<section class="ai-radar-bm-section">'
        '<div class="ai-radar-section-head"><h2 class="ai-radar-h2">我們對標誰</h2><span class="ai-radar-section-sub">各自做得好在哪、我們要學什麼</span></div>'
        '<div class="ai-radar-bm-table-wrap"><table class="ai-radar-bm-table">'
        '<thead><tr><th>網站</th><th>規模／定位</th><th>做得好在哪</th><th>我們學什麼</th></tr></thead>'
        '<tbody>' + trs + '</tbody></table></div>'
        '<p class="ai-radar-bm-note">資料整理自各站公開頁面與搜尋結果（2026-12-22 查證）。規模數字會隨時間變動，以各站公告為準。</p>'
        '</section>'
        '<section class="ai-radar-bm-section">'
        '<div class="ai-radar-section-head"><h2 class="ai-radar-h2">我們的不一樣</h2><span class="ai-radar-section-sub">五個不能讓的差異點</span></div>'
        '<div class="ai-radar-diffgrid">' + diff_html + '</div>'
        '</section>'
        '<section class="ai-radar-bm-section">'
        '<div class="ai-radar-section-head"><h2 class="ai-radar-h2">我們要怎麼長到那麼大</h2><span class="ai-radar-section-sub">先內容與訂閱者，再變現</span></div>'
        '<div class="ai-radar-roadmap">'
        '<div class="ai-radar-roadmap-step"><span class="ai-radar-roadmap-phase">第一階段</span><h3>內容資產</h3><p>每天追最新來源、每週整理主題技能包；把每個案例寫成「做了什麼→怎麼做→注意事項→可複製 Prompt→原文出處」。</p></div>'
        '<div class="ai-radar-roadmap-step"><span class="ai-radar-roadmap-phase">第二階段</span><h3>流量與訂閱</h3><p>用任務入口、分類頁、Prompt 技能庫與每日精選做 SEO；搭配 Threads、IG、電子報分享，累積可重複觸達的訂閱名單。</p></div>'
        '<div class="ai-radar-roadmap-step"><span class="ai-radar-roadmap-phase">第三階段</span><h3>變現</h3><p>除了免費內容，發展工具商實戰案例合作、電子報贊助、進階 Prompt 包、課程與會員，像 TheAI 學院向廠商收曝光與內容製作費。</p></div>'
        '</div>'
        '</section>'
        '<section class="ai-radar-bm-section">'
        '<div class="ai-radar-section-head"><h2 class="ai-radar-h2">來源策略</h2><span class="ai-radar-section-sub">不再只靠單一網站</span></div>'
        '<div class="ai-radar-bm-callout">'
        '<p>先前依賴的 agentusecases.ai 已停在 2026-12-07。接下來改為多來源：Muse 官方與社群、Threads／IG／X 的實測貼文、YouTube 教學、Reddit 討論、國內外 AI 情報站與工具官方網誌；以自動收集搭配每週人工選題與查證。</p>'
        '<p>核心原則：<strong>每一則都要找得到原文出處</strong>；沒有來源的資訊不寫成案例，過時的做法要標明日期與限制。</p>'
        '</div>'
        '</section>'
        '<div class="ai-radar-cta ai-radar-bm-cta">'
        '<div class="ai-radar-cta-title">想看我們怎麼把案例變成可用的技能？</div>'
        '<p class="ai-radar-cta-text">先看每日精選，或免費訂閱電子報，解鎖全站完整做法與 Prompt。</p>'
        '<div class="ai-radar-bm-cta-actions"><a class="ai-radar-btn ai-radar-btn-primary" href="daily.html">看每日精選</a><a class="ai-radar-btn ai-radar-btn-ghost" href="subscribe.html">免費訂閱電子報</a></div>'
        '</div>'
        '</div>'
    )


def prompts_main(articles):
    ps = sorted([a for a in articles if (a.get('prompt') or '').strip()], key=lambda a: a.get('date', ''), reverse=True)
    opts = ''.join('<option value="' + k + '">' + esc(l) + '</option>' for k, l, *_ in CATEGORIES)
    cards = []
    for i, a in enumerate(ps):
        c = cat_of(a.get('category'))
        ag = agent_label(a.get('agent'))
        hay = re.sub(r'\s+', ' ', f'{a.get("title", "")} {a.get("summary", "")} {a.get("prompt", "")} {c["label"]} {ag}').lower()
        cards.append(
            '<article class="ai-radar-prompt-card" data-ar-prompt-card data-cat="' + c["key"] + '" data-search="' + esc(hay) + '">'
            '<div class="ai-radar-prompt-card-top"><span class="ai-radar-prompt-card-cat">' + esc(c["label"]) + '</span>'
            '<span class="ai-radar-prompt-card-agent">' + esc(ag) + '</span>'
            '<span class="ai-radar-prompt-card-date">' + esc(fmt_date(a.get("date", ""))) + '</span></div>'
            '<h2 class="ai-radar-prompt-card-title"><a href="article/' + a["slug"] + '.html">' + esc(a.get("title", "")) + '</a></h2>'
            '<p class="ai-radar-prompt-card-summary">' + esc(clip(a.get("summary", ""), 130)) + '</p>'
            '<div class="ai-radar-prompt-gate">'
            '<p class="ai-radar-prompt-preview">' + esc(clip(a.get("prompt", ""), 118)) + '</p>'
            '<a class="ai-radar-btn ai-radar-btn-primary ai-radar-btn-sm" href="subscribe.html">免費訂閱解鎖完整 Prompt</a>'
            '</div>'
            '<div class="ai-radar-prompt-full">'
            '<pre class="ai-radar-prompt-body" id="prompt-lib-' + str(i) + '">' + esc(a.get("prompt", "")) + '</pre>'
            '<div class="ai-radar-prompt-actions">'
            '<button type="button" class="ai-radar-copy-btn" data-ar-copy="prompt-lib-' + str(i) + '">複製 Prompt</button>'
            '<a class="ai-radar-prompt-article-link" href="article/' + a["slug"] + '.html">看完整實戰案例 →</a>'
            '</div></div></article>'
        )
    return (
        '<div class="ai-radar-main-inner ai-radar-prompts-page">'
        '<header class="ai-radar-page-head">'
        '<div class="ai-radar-section-kicker">PROMPT LIBRARY</div>'
        '<h1 class="ai-radar-h1">Prompt 技能庫</h1>'
        '<p class="ai-radar-lead">從真實實戰案例抽出的可直接複製 Prompt。免費訂閱電子報，解鎖全站完整 Prompt；每一組都對應一篇看得到做法的案例。</p>'
        '<div class="ai-radar-stats"><span class="ai-radar-stat"><strong>' + str(len(ps)) + '</strong> 組 Prompt</span><span class="ai-radar-stat">依用途分類</span><span class="ai-radar-stat">持續更新</span></div>'
        '</header>'
        '<div class="ai-radar-prompt-toolbar">'
        '<input class="ai-radar-search-input" id="arPromptSearch" type="search" placeholder="搜尋 Prompt、工具或用途，例如「Muse」「客服」「IG」">'
        '<select class="ai-radar-select" id="arPromptCat" aria-label="依用途篩選"><option value="">全部用途</option>' + opts + '</select>'
        '</div>'
        '<div class="ai-radar-result-line" id="arPromptCount">共 ' + str(len(ps)) + ' 組 Prompt</div>'
        '<div class="ai-radar-prompt-list" id="arPromptList">' + ''.join(cards) + '</div>'
        '<div class="ai-radar-empty" id="arPromptEmpty" style="display:none"><div class="ai-radar-empty-title">找不到符合的 Prompt</div><p>換個關鍵字或用途試試。</p></div>'
        '<footer class="ai-radar-foot">每一組 Prompt 都來自一篇有原文出處的實戰案例。每日更新。</footer>'
        '</div>'
    )


def tools_main(articles):
    counts = {}
    for a in articles:
        k = a.get('agent', 'other')
        counts.setdefault(k, []).append(a)
    items = sorted(counts.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    cards = []
    for k, arr in items:
        arr_sorted = sorted(arr, key=lambda a: (a.get('date', ''), 1 if is_featured(a) else 0), reverse=True)
        label = agent_label(k)
        cats = []
        for a in arr:
            cl = cat_of(a.get('category'))['label']
            if cl not in cats:
                cats.append(cl)
        links = ''.join(
            '<a class="ai-radar-toolcard-link" href="article/' + a['slug'] + '.html">' + esc(clip(a.get('title', ''), 46)) + '</a>'
            for a in arr_sorted[:3]
        )
        latest = max([a.get('date', '') for a in arr] or [''])
        hay = re.sub(r'\s+', ' ', (label + ' ' + ' '.join(cats) + ' ' + ' '.join(a.get('title', '') for a in arr)).lower())
        cards.append(
            '<article class="ai-radar-toolcard" data-ar-tool-card data-search="' + esc(hay) + '">'
            '<div class="ai-radar-toolcard-head"><h2 class="ai-radar-toolcard-name"><a href="agent/' + k + '.html">' + esc(label) + '</a></h2>'
            '<span class="ai-radar-toolcard-count">' + str(len(arr)) + ' 則案例</span></div>'
            '<p class="ai-radar-toolcard-cats">' + esc('、'.join(cats[:4])) + '</p>'
            '<div class="ai-radar-toolcard-links">' + links + '</div>'
            '<div class="ai-radar-toolcard-foot"><span>最近更新：' + esc(fmt_date(latest)) + '</span>'
            '<a class="ai-radar-toolcard-more" href="agent/' + k + '.html">看全部 ' + esc(label) + ' 案例 →</a></div>'
            '</article>'
        )
    return (
        '<div class="ai-radar-main-inner">'
        '<header class="ai-radar-page-head">'
        '<div class="ai-radar-section-kicker">AI TOOL DIRECTORY</div>'
        '<h1 class="ai-radar-h1">AI 工具目錄</h1>'
        '<p class="ai-radar-lead">不是工具規格表，而是「每個工具真的被拿來做什麼」：整理站內所有實戰案例，照工具分類，看得到做法、結果與可複製的 Prompt。</p>'
        '<div class="ai-radar-stats"><span class="ai-radar-stat"><strong>' + str(len(items)) + '</strong> 種工具</span><span class="ai-radar-stat"><strong>' + str(len(articles)) + '</strong> 則案例</span><span class="ai-radar-stat">每日更新</span></div>'
        '</header>'
        '<div class="ai-radar-prompt-toolbar"><input class="ai-radar-search-input" id="arToolSearch" type="search" placeholder="搜尋工具、用途或案例，例如「Muse」「客服」「簡報」"></div>'
        '<div class="ai-radar-result-line" id="arToolCount">共 ' + str(len(items)) + ' 種工具</div>'
        '<div class="ai-radar-toolgrid" id="arToolList">' + ''.join(cards) + '</div>'
        '<div class="ai-radar-empty" id="arToolEmpty" style="display:none"><div class="ai-radar-empty-title">找不到符合的工具</div><p>換個關鍵字試試。</p></div>'
        '<footer class="ai-radar-foot">每一則都附原文出處與完整做法。每日自動更新。</footer>'
        '</div>'
    )


def ranking_main(articles):
    tool_counts = {}
    cat_counts = {}
    for a in articles:
        k = a.get('agent', 'other')
        tool_counts.setdefault(k, []).append(a)
        ck = a.get('category', 'other')
        cat_counts.setdefault(ck, []).append(a)
    tool_rows = []
    for i, (k, arr) in enumerate(sorted(tool_counts.items(), key=lambda kv: (-len(kv[1]), kv[0])), 1):
        latest = max([a.get('date', '') for a in arr] or [''])
        top_cat = cat_of(sorted(arr, key=lambda a: a.get('date', ''), reverse=True)[0].get('category')).get('label', '其他')
        tool_rows.append(
            '<tr><td class="ai-radar-rank-num">' + str(i) + '</td>'
            '<td><a class="ai-radar-rank-link" href="agent/' + k + '.html">' + esc(agent_label(k)) + '</a></td>'
            '<td>' + str(len(arr)) + ' 則</td><td>' + esc(top_cat) + '</td><td>' + esc(fmt_date(latest)) + '</td></tr>'
        )
    cat_rows = []
    for i, (k, arr) in enumerate(sorted(cat_counts.items(), key=lambda kv: (-len(kv[1]), kv[0])), 1):
        c = cat_of(k)
        latest = max([a.get('date', '') for a in arr] or [''])
        cat_rows.append(
            '<tr><td class="ai-radar-rank-num">' + str(i) + '</td>'
            '<td><a class="ai-radar-rank-link" href="category/' + c['key'] + '.html">' + esc(c['label']) + '</a></td>'
            '<td>' + str(len(arr)) + ' 則</td><td>' + esc(c['blurb']) + '</td><td>' + esc(fmt_date(latest)) + '</td></tr>'
        )
    latest = sorted(articles, key=lambda a: a.get('date', ''), reverse=True)[:12]
    latest_items = ''.join(
        '<li class="ai-radar-rank-latest-item"><a href="article/' + a['slug'] + '.html">' + esc(a.get('title', '')) + '</a>'
        '<span>' + esc(fmt_date(a.get('date', ''))) + ' · ' + esc(agent_label(a.get('agent'))) + '</span></li>'
        for a in latest
    )
    return (
        '<div class="ai-radar-main-inner">'
        '<header class="ai-radar-page-head">'
        '<div class="ai-radar-section-kicker">RANKING</div>'
        '<h1 class="ai-radar-h1">排行榜</h1>'
        '<p class="ai-radar-lead">用站內收錄的實戰案例數排序，看哪些工具與用途最多人拿來實戰。不是流量排行，而是內容收錄排行。</p>'
        '</header>'
        '<section class="ai-radar-bm-section">'
        '<div class="ai-radar-section-head"><h2 class="ai-radar-h2">工具收錄排行</h2><span class="ai-radar-section-sub">依案例數</span></div>'
        '<div class="ai-radar-bm-table-wrap"><table class="ai-radar-bm-table ai-radar-rank-table">'
        '<thead><tr><th>#</th><th>工具</th><th>案例數</th><th>近期主題</th><th>最近更新</th></tr></thead>'
        '<tbody>' + ''.join(tool_rows) + '</tbody></table></div>'
        '</section>'
        '<section class="ai-radar-bm-section">'
        '<div class="ai-radar-section-head"><h2 class="ai-radar-h2">主題收錄排行</h2><span class="ai-radar-section-sub">依案例數</span></div>'
        '<div class="ai-radar-bm-table-wrap"><table class="ai-radar-bm-table ai-radar-rank-table">'
        '<thead><tr><th>#</th><th>主題</th><th>案例數</th><th>用途</th><th>最近更新</th></tr></thead>'
        '<tbody>' + ''.join(cat_rows) + '</tbody></table></div>'
        '</section>'
        '<section class="ai-radar-bm-section">'
        '<div class="ai-radar-section-head"><h2 class="ai-radar-h2">最新上架</h2><span class="ai-radar-section-sub">最近 12 則</span></div>'
        '<ul class="ai-radar-rank-latest">' + latest_items + '</ul>'
        '</section>'
        '<footer class="ai-radar-foot">排行依站內收錄案例數計算，每日更新。</footer>'
        '</div>'
    )


def generator_main(articles):
    return r"""
<div class="ai-radar-main-inner ai-radar-generator">
<header class="ai-radar-page-head">
<div class="ai-radar-section-kicker">PROMPT GENERATOR</div>
<h1 class="ai-radar-h1">Prompt 產生器</h1>
<p class="ai-radar-lead">不知道怎麼開口叫 AI 做事？選好身分、目標、語氣與輸出格式，這裡幫你組出一組可以直接複製的繁中 Prompt。想更進階，再回去看實戰案例的做法。</p>
</header>
<form class="ai-radar-gen-form" id="arPromptGen">
<div class="ai-radar-gen-grid">
<label class="ai-radar-gen-field"><span>你是誰</span>
<select class="ai-radar-select" id="genRole">
<option>行銷小編</option><option>電商老闆</option><option>上班族</option><option>自媒體創作者</option><option>客服人員</option><option>接案者</option><option>老師</option><option>學生</option><option>工程師</option><option>其他</option>
</select></label>
<label class="ai-radar-gen-field"><span>目標</span>
<input class="ai-radar-search-input" id="genGoal" type="text" placeholder="例：寫 5 則 IG 貼文推廣新品" required></label>
<label class="ai-radar-gen-field"><span>給誰看</span>
<input class="ai-radar-search-input" id="genAudience" type="text" placeholder="例：25-35 歲台灣上班族"></label>
<label class="ai-radar-gen-field"><span>語氣</span>
<select class="ai-radar-select" id="genTone">
<option>親切、像朋友聊天</option><option>專業、條理清楚</option><option>直接、講重點</option><option>幽默、有記憶點</option><option>簡潔、少廢話</option>
</select></label>
<label class="ai-radar-gen-field"><span>輸出格式</span>
<select class="ai-radar-select" id="genFormat">
<option>清單</option><option>步驟教學</option><option>表格</option><option>社群貼文</option><option>Email</option><option>短影音腳本</option><option>程式碼</option>
</select></label>
<label class="ai-radar-gen-field"><span>限制或補充</span>
<input class="ai-radar-search-input" id="genLimit" type="text" placeholder="例：不要超過 300 字、不要用行話"></label>
</div>
<button class="ai-radar-btn ai-radar-btn-primary ai-radar-btn-lg" type="submit">產生我的 Prompt</button>
</form>
<section class="ai-radar-gen-result" id="arGenResult" style="display:none">
<div class="ai-radar-prompt-head"><span class="ai-radar-prompt-label">你的 Prompt</span><button type="button" class="ai-radar-copy-btn" data-ar-copy="arPromptOut">複製 Prompt</button></div>
<pre class="ai-radar-prompt-body" id="arPromptOut"></pre>
</section>
<section class="ai-radar-bm-section">
<div class="ai-radar-section-head"><h2 class="ai-radar-h2">想直接抄成功做法？</h2><span class="ai-radar-section-sub">從真實案例開始</span></div>
<div class="ai-radar-bm-callout"><p>這個產生器幫你起步；如果你想知道「真的有人怎麼做、做到什麼結果」，去看 Prompt 技能庫與每日精選，每一組 Prompt 都綁定一篇有來源的實戰案例。</p></div>
<div class="ai-radar-bm-cta-actions"><a class="ai-radar-btn ai-radar-btn-primary" href="prompts.html">看 Prompt 技能庫</a><a class="ai-radar-btn ai-radar-btn-ghost" href="daily.html">看每日精選</a></div>
</section>
</div>
"""


def learn_main(articles):
    steps = [
        ('01', '先搞懂有哪些工具', '看 AI 工具目錄，知道每個工具在站內被拿來做什麼，不用先背規格。', 'tools.html', '打開 AI 工具目錄'),
        ('02', '挑一個你想解決的任務', '從「我想用 AI 做…」入口挑選情境：寫貼文、回客服、自動化、比價、旅遊、寫程式。', 'index.html#tasks', '挑一個任務'),
        ('03', '看別人真的怎麼做', '每篇案例固定整理：做了什麼、怎麼做到、結果如何、要注意什麼，還有原文出處。', 'daily.html', '看每日精選'),
        ('04', '直接複製 Prompt 來用', '從 Prompt 技能庫找同類情境的 Prompt；訂閱後可看完整內容並一鍵複製。', 'prompts.html', '打開 Prompt 技能庫'),
        ('05', '用產生器組自己的 Prompt', '不知道怎麼開口時，用 Prompt 產生器選身分、目標、語氣與格式。', 'generator.html', '試試 Prompt 產生器'),
        ('06', '每天收到最新玩法', '免費訂閱電子報，每天收到最值得看的實戰案例；也可以從技能包專題一次學一整組。', 'subscribe.html', '免費訂閱電子報'),
    ]
    cards = ''.join(
        '<a class="ai-radar-learncard" href="' + href + '"><span class="ai-radar-learncard-num">' + num + '</span>'
        '<h2>' + esc(title) + '</h2><p>' + esc(desc) + '</p><span class="ai-radar-learncard-cta">' + esc(cta) + ' →</span></a>'
        for num, title, desc, href, cta in steps
    )
    return (
        '<div class="ai-radar-main-inner">'
        '<header class="ai-radar-page-head">'
        '<div class="ai-radar-section-kicker">LEARNING PATH</div>'
        '<h1 class="ai-radar-h1">學習路徑</h1>'
        '<p class="ai-radar-lead">第一次來不知道從哪開始？照這 6 步走，30 分鐘內從「知道有哪些工具」到「做出第一個可複製的成果」。</p>'
        '<div class="ai-radar-stats"><span class="ai-radar-stat"><strong>6</strong> 個步驟</span><span class="ai-radar-stat">新手友善</span><span class="ai-radar-stat">可照著做</span></div>'
        '</header>'
        '<div class="ai-radar-learngrid">' + cards + '</div>'
        '<section class="ai-radar-bm-section"><div class="ai-radar-bm-callout">'
        '<p><strong>建議節奏：</strong>第 1 天選 1 個工具看 2 篇案例；第 2 天複製 1 組 Prompt 實際跑一次；第 3 天用產生器改成自己的工作情境；之後每天花 5 分鐘看每日精選。</p>'
        '</div></section>'
        '<footer class="ai-radar-foot">想收到每天的新案例？<a href="subscribe.html">免費訂閱電子報</a></footer>'
        '</div>'
    )


def glossary_main(articles):
    terms = [
        ('AI Agent', 'AI 代理', '能自己規劃步驟、呼叫工具、完成多步驟任務的 AI，不只是回答問題。'),
        ('Prompt', '提示詞', '你給 AI 的指令與背景資訊；寫清楚目標、範圍、格式與限制，結果通常差很多。'),
        ('MCP', 'Model Context Protocol', '讓 AI 連接外部工具與資料的協定，例如連接 Gmail、日曆、資料庫或檔案。'),
        ('Tool Calling', '工具呼叫', 'AI 依照任務需要，呼叫搜尋、程式、API 或其他工具來完成工作。'),
        ('RAG', '檢索增強生成', '先從你的文件或資料庫檢索相關內容，再讓 AI 根據內容回答，減少亂編。'),
        ('Context Window', '上下文視窗', 'AI 一次能記住的文字量；太長會忘或成本變高，需要分段與摘要。'),
        ('Token', '符元', 'AI 計費與計算長度的單位，中文與英文的換算不同；用量大時要注意額度。'),
        ('Fine-tuning', '微調', '用特定資料再訓練模型，讓它更符合某個任務；通常比直接寫 Prompt 成本高。'),
        ('Chain of Thought', '思維鏈', '請 AI 先列步驟再回答，常用於推理、數學與多步驟規劃。'),
        ('Hallucination', '幻覺', 'AI 產生看似合理但實際錯誤或捏造的內容；重要資訊要查來源。'),
        ('Structured Output', '結構化輸出', '要求 AI 用 JSON、表格或固定欄位回答，方便後續程式處理。'),
        ('Guardrails', '防護規則', '限制 AI 可以做什麼、不能做什麼，例如不能寄信、不能改資料、不能碰個資。'),
        ('Workflow', '工作流程', '把多個步驟串起來自動執行，例如收到信→分類→回覆→記到表格。'),
        ('Routine', '例行任務', '固定在特定時間或條件下自動執行的任務，例如每天早上整理晨間簡報。'),
        ('System Prompt', '系統提示詞', '在對話開始前設定 AI 的身分、規則與語氣，影響整個對話的行為。'),
        ('Few-shot', '少量範例', '在 Prompt 裡放幾個輸入輸出範例，讓 AI 模仿你要的格式與風格。'),
        ('Function Calling', '函式呼叫', '模型依需求呼叫你提供的函式，取得資料或執行動作。'),
        ('Multimodal', '多模態', 'AI 同時理解文字、圖片、音訊或影片等多種輸入。'),
        ('Sub-agent', '子代理', '主代理把任務拆給其他代理處理，再彙整結果；可平行加速或分工。'),
        ('Human-in-the-loop', '人工確認', '在 AI 送出、寄信、付款或修改重要資料前，先由人檢查與批准。'),
    ]
    items = ''.join(
        '<div class="ai-radar-glossary-item" id="term-' + str(i) + '"><div class="ai-radar-glossary-term"><strong>' + esc(en) + '</strong><span>' + esc(zh) + '</span></div>'
        '<p>' + esc(desc) + '</p></div>'
        for i, (en, zh, desc) in enumerate(terms, 1)
    )
    return (
        '<div class="ai-radar-main-inner">'
        '<header class="ai-radar-page-head">'
        '<div class="ai-radar-section-kicker">AI GLOSSARY</div>'
        '<h1 class="ai-radar-h1">AI 詞彙表</h1>'
        '<p class="ai-radar-lead">看案例時常遇到的名詞，用白話解釋一次。不需要背，遇到再回來查就好。</p>'
        '<div class="ai-radar-stats"><span class="ai-radar-stat"><strong>' + str(len(terms)) + '</strong> 個名詞</span><span class="ai-radar-stat">白話解釋</span></div>'
        '</header>'
        '<div class="ai-radar-glossary-list">' + items + '</div>'
        '<footer class="ai-radar-foot">覺得哪個名詞可以解釋得更清楚？<a href="join.html">告訴我們</a></footer>'
        '</div>'
    )


def packs_main(articles):
    by_slug = {a['slug']: a for a in articles}
    cards = []
    for pack in PACKS:
        valid = [by_slug[s] for s in pack['slugs'] if s in by_slug]
        pc = cat_of('operations')
        cards.append(
            '<a class="ai-radar-packcard" href="pack/' + pack['slug'] + '.html">'
            '<span class="ai-radar-packcard-icon" style="background:linear-gradient(135deg, ' + pc['c1'] + ', ' + pc['c2'] + ')">' + symbol_svg(PACK_ICONS.get(pack['slug'], 'spark'), 'ai-radar-packcard-glyph') + '</span>'
            '<div class="ai-radar-packcard-kicker">' + esc(pack['kicker']) + '</div>'
            '<h2>' + esc(pack['title']) + '</h2>'
            '<p>' + esc(pack['blurb']) + '</p>'
            '<div class="ai-radar-packcard-meta">' + str(len(valid)) + ' 篇案例 · ' + str(len([a for a in valid if a.get('prompt')])) + ' 組 Prompt</div>'
            '<span class="ai-radar-packcard-cta">打開技能包 →</span></a>'
        )
    return (
        '<div class="ai-radar-main-inner">'
        '<header class="ai-radar-page-head">'
        '<div class="ai-radar-section-kicker">SKILL PACKS</div>'
        '<h1 class="ai-radar-h1">技能包專題</h1>'
        '<p class="ai-radar-lead">像一本小專題，把同一個主題的實戰案例收在一起：一次看懂某個工具或工作流程怎麼用、有哪些 Prompt 可以直接抄。</p>'
        '<div class="ai-radar-stats"><span class="ai-radar-stat"><strong>' + str(len(PACKS)) + '</strong> 個技能包</span><span class="ai-radar-stat">陸續新增</span></div>'
        '</header>'
        '<div class="ai-radar-packgrid">' + ''.join(cards) + '</div>'
        '<footer class="ai-radar-foot">想看哪個主題的技能包？<a href="join.html">投稿許願</a></footer>'
        '</div>'
    )


def pack_page_main(pack, articles):
    by_slug = {a['slug']: a for a in articles}
    valid = sorted([by_slug[s] for s in pack['slugs'] if s in by_slug], key=lambda a: a.get('date', ''), reverse=True)
    grid = ''.join(card_html(a, '../') for a in valid)
    return (
        '<div class="ai-radar-main-inner">'
        '<header class="ai-radar-page-head">'
        '<div class="ai-radar-crumb"><a class="ai-radar-crumb-link" href="../packs.html">技能包專題</a><span class="ai-radar-dot">/</span><span>' + esc(pack['title']) + '</span></div>'
        '<div class="ai-radar-section-kicker">' + esc(pack['kicker']) + '</div>'
        '<h1 class="ai-radar-h1">' + esc(pack['title']) + '</h1>'
        '<p class="ai-radar-lead">' + esc(pack['blurb']) + '</p>'
        '<div class="ai-radar-stats"><span class="ai-radar-stat"><strong>' + str(len(valid)) + '</strong> 篇案例</span><span class="ai-radar-stat"><strong>' + str(len([a for a in valid if a.get('prompt')])) + '</strong> 組 Prompt</span></div>'
        '</header>'
        '<div class="ai-radar-grid">' + grid + '</div>'
        '<footer class="ai-radar-foot">想收到這個主題的新案例？<a href="../subscribe.html">免費訂閱電子報</a></footer>'
        '</div>'
    )


def join_main(articles):
    return (
        '<div class="ai-radar-main-inner">'
        '<header class="ai-radar-page-head">'
        '<div class="ai-radar-section-kicker">JOIN & CONTRIBUTE</div>'
        '<h1 class="ai-radar-h1">投稿與共學</h1>'
        '<p class="ai-radar-lead">這個站的內容來自公開分享的實戰。如果你也有一個用 AI 做出來的做法，歡迎投稿；或者先訂閱電子報，一起每天進步 1%。</p>'
        '</header>'
        '<div class="ai-radar-learngrid ai-radar-joingrid">'
        '<div class="ai-radar-learncard"><span class="ai-radar-learncard-num">投稿</span><h2>分享你的 AI 實戰</h2><p>寫下你做了什麼、怎麼做到、結果如何、最關鍵的 Prompt，還有原始出處。我們會整理成案例，讓更多人照著做。</p><a class="ai-radar-btn ai-radar-btn-primary ai-radar-btn-sm" href="mailto:ai5888@muse.ai?subject=' + urllib.parse.quote('投稿 AI 實戰案例') + '">寄到 ai5888@muse.ai →</a></div>'
        '<a class="ai-radar-learncard" href="subscribe.html"><span class="ai-radar-learncard-num">訂閱</span><h2>加入每日精選電子報</h2><p>每天一封，整理最值得看的 AI 實戰案例。免費訂閱後可在網頁內閱讀完整做法與 Prompt。</p><span class="ai-radar-learncard-cta">免費訂閱 →</span></a>'
        '<a class="ai-radar-learncard" href="packs.html"><span class="ai-radar-learncard-num">共學</span><h2>從技能包開始一起做</h2><p>挑一個主題，照著案例與 Prompt 做一遍；做完再投稿你的版本，讓下一個人更容易上手。</p><span class="ai-radar-learncard-cta">看技能包 →</span></a>'
        '</div>'
        '<section class="ai-radar-bm-section"><div class="ai-radar-bm-callout"><p><strong>我們怎麼處理投稿：</strong>確認來源與日期、整理成固定格式、補上注意事項與 Prompt；不確定的資訊會標明，不把沒有來源的內容寫成案例。</p></div></section>'
        '</div>'
    )


def news_main(news):
    items = news.get('items', []) if isinstance(news, dict) else []
    rows = []
    for it in items:
        rows.append(
            '<article class="ai-radar-news-item">'
            '<div class="ai-radar-news-meta"><span class="ai-radar-news-source">' + esc(it.get('source', '')) + '</span>'
            '<span>' + esc(it.get('date', '')) + '</span></div>'
            '<h2 class="ai-radar-news-title"><a href="' + esc(it.get('link', '#')) + '" target="_blank" rel="noopener noreferrer">' + esc(it.get('title', '')) + ' ↗</a></h2>'
            '<p class="ai-radar-news-summary">' + esc(it.get('summary', '')) + '</p>'
            '</article>'
        )
    sources = '、'.join(news.get('sources', [])) if isinstance(news, dict) else ''
    return (
        '<div class="ai-radar-main-inner">'
        '<header class="ai-radar-page-head">'
        '<div class="ai-radar-section-kicker">DAILY RADAR</div>'
        '<h1 class="ai-radar-h1">今日 AI 雷達</h1>'
        '<p class="ai-radar-lead">每天自動抓取對標網站的最新公開內容：TheAI 學院、AI郵報、Prompts AI 指令庫。這裡先看最新標題與摘要，點進原文看完整內容；網站每天 06:00 更新。</p>'
        '<div class="ai-radar-stats"><span class="ai-radar-stat"><strong>' + str(len(items)) + '</strong> 則最新情報</span><span class="ai-radar-stat">來源：' + esc(sources) + '</span><span class="ai-radar-stat">每日更新</span></div>'
        '</header>'
        '<div class="ai-radar-news-list">' + ''.join(rows) + '</div>'
        '<footer class="ai-radar-foot">想收到每天的整理？<a href="subscribe.html">免費訂閱電子報</a></footer>'
        '</div>'
    )


def cover_style(category):
    c = cat_of(category)
    return f'background:linear-gradient(135deg, {c["c1"]}, {c["c2"]})'


def cover_html(a, size='', href=None, rel='', icon_only=False):
    c = cat_of(a.get('category'))
    cls = 'ai-radar-cover' + (f' ai-radar-cover-{size}' if size else '') + (' ai-radar-cover-icononly' if icon_only else '')
    sym = pick_symbol(a)
    inner = (
        pattern_svg(a)
        + f'<span class="ai-radar-cover-art" aria-hidden="true">{symbol_svg(sym, "ai-radar-cover-symbol")}</span>'
        + f'<div class="ai-radar-cover-top"><span class="ai-radar-cover-cat">{esc(c["en"])}</span>'
        + f'<span class="ai-radar-cover-agent">{esc(agent_label(a.get("agent")))}</span></div>'
        + ('' if icon_only else f'<div class="ai-radar-cover-title">{esc(a.get("title", ""))}</div>')
    )
    if href:
        return f'<a class="{cls}" style="{cover_style_for(a)};text-decoration:none" href="{href}">{inner}</a>'
    return f'<div class="{cls}" style="{cover_style_for(a)}">{inner}</div>'


def card_html(a, rel=''):
    href = f'{rel}article/{a["slug"]}.html'
    prompt_line = ''
    if a.get('prompt'):
        prompt_line = f'<p class="ai-radar-card-prompt"><span class="ai-radar-card-prompt-label">關鍵 Prompt</span>{esc(clip(a.get("prompt"), 46))}</p>'
    what_line = ''
    if a.get('what'):
        what_line = f'<p class="ai-radar-card-what"><span class="ai-radar-card-prompt-label">做了什麼</span>{esc(clip(a.get("what"), 58))}</p>'
    return (
        f'<a class="ai-radar-card" href="{href}">'
        f'{cover_html(a)}'
        f'<div class="ai-radar-card-body"><p class="ai-radar-card-summary">{esc(a.get("summary", ""))}</p>'
        + what_line + prompt_line +
        f'<div class="ai-radar-card-meta"><span>{esc(agent_label(a.get("agent")))}</span>'
        f'<span class="ai-radar-dot">·</span><span>{esc(fmt_date(a.get("date", "")))}</span>'
        + ('<span class="ai-radar-pill">精選</span>' if is_featured(a) else '')
        + '</div></div></a>'
    )


def feature_html(a):
    c = cat_of(a.get('category'))
    prompt_line = ''
    if a.get('prompt'):
        prompt_line = f'<p class="ai-radar-feature-prompt"><span>關鍵 Prompt</span>{esc(clip(a.get("prompt"), 42))}</p>'
    return (
        f'<a class="ai-radar-feature" href="article/{a["slug"]}.html">'
        f'<div class="ai-radar-feature-cover">{cover_html(a, icon_only=True)}</div>'
        f'<div class="ai-radar-feature-body">'
        f'<div class="ai-radar-feature-kicker"><span class="ai-radar-feature-dot" style="background:{c["c1"]}"></span>'
        f'{esc(c["label"])} · {esc(agent_label(a.get("agent")))}</div>'
        f'<div class="ai-radar-feature-title">{esc(a.get("title", ""))}</div>'
        f'<p class="ai-radar-feature-summary">{esc(a.get("summary", ""))}</p>'
        + prompt_line +
        f'<div class="ai-radar-feature-meta">{esc(fmt_date(a.get("date", "")))} · 看完整做法 →</div>'
        f'</div></a>'
    )


def sidebar_html(rel, active, articles):
    cat_count = {}
    agent_count = {}
    for a in articles:
        cat_count[a.get('category')] = cat_count.get(a.get('category'), 0) + 1
        agent_count[a.get('agent')] = agent_count.get(a.get('agent'), 0) + 1
    agent_list = sorted([(k, v) for k, v in agent_count.items() if v > 0], key=lambda kv: -kv[1])[:12]
    parts = [
        f'<aside class="ai-radar-sidebar">',
        f'<a class="ai-radar-brand" href="{rel}index.html"><span class="ai-radar-logo">AI</span>'
        f'<span class="ai-radar-brand-text"><span class="ai-radar-brand-name">{SITE_NAME}</span>'
        f'<span class="ai-radar-brand-sub">{SITE_TAGLINE}</span></span></a>',
        f'<p class="ai-radar-tagline">看別人怎麼用 AI 做出成果，照著做就能複製。每日整理真實案例、完整做法與可複製 Prompt。</p>',
        f'<div class="ai-radar-cta"><div class="ai-radar-cta-title">免費訂閱電子報</div>'
        f'<p class="ai-radar-cta-text">每天一封，精選當日最值得看的 AI 實戰案例。免費訂閱後，在網頁內閱讀完整做法與 Prompt。</p>'
        f'<a class="ai-radar-btn ai-radar-btn-primary" href="{rel}subscribe.html">免費訂閱</a></div>',
        f'<nav class="ai-radar-nav" aria-label="主要導覽">'
        f'<a class="ai-radar-nav-item{" is-active" if active == "home" else ""}" href="{rel}index.html">全部實戰案例</a>'
        f'<a class="ai-radar-nav-item{" is-active" if active == "news" else ""}" href="{rel}news.html">今日 AI 雷達</a>'
        f'<a class="ai-radar-nav-item{" is-active" if active == "daily" else ""}" href="{rel}daily.html">每日精選</a>'
        f'<a class="ai-radar-nav-item{" is-active" if active == "prompts" else ""}" href="{rel}prompts.html">Prompt 技能庫</a>'
        f'<a class="ai-radar-nav-item{" is-active" if active == "generator" else ""}" href="{rel}generator.html">Prompt 產生器</a>'
        f'<a class="ai-radar-nav-item{" is-active" if active == "tools" else ""}" href="{rel}tools.html">AI 工具目錄</a>'
        f'<a class="ai-radar-nav-item{" is-active" if active == "ranking" else ""}" href="{rel}ranking.html">排行榜</a>'
        f'<a class="ai-radar-nav-item{" is-active" if active == "benchmark" else ""}" href="{rel}benchmark.html">對標與差異化</a>'
        f'<a class="ai-radar-nav-item{" is-active" if active == "subscribe" else ""}" href="{rel}subscribe.html">免費訂閱</a>'
        f'</nav>',
        f'<div class="ai-radar-side-section"><div class="ai-radar-side-title">探索資源</div>'
        f'<a class="ai-radar-side-link{" is-active" if active == "learn" else ""}" href="{rel}learn.html"><span>學習路徑</span><span class="ai-radar-count">6 步</span></a>'
        f'<a class="ai-radar-side-link{" is-active" if active == "packs" else ""}" href="{rel}packs.html"><span>技能包專題</span><span class="ai-radar-count">{len(PACKS)}</span></a>'
        f'<a class="ai-radar-side-link{" is-active" if active == "glossary" else ""}" href="{rel}glossary.html"><span>AI 詞彙表</span><span class="ai-radar-count">20</span></a>'
        f'<a class="ai-radar-side-link{" is-active" if active == "join" else ""}" href="{rel}join.html"><span>投稿與共學</span></a>'
        f'</div>',
        f'<div class="ai-radar-side-section"><div class="ai-radar-side-title">分類</div>',
    ]
    for k, l, e, b, c1, c2, mk in CATEGORIES:
        act = ' is-active' if active == f'category/{k}' else ''
        parts.append(
            f'<a class="ai-radar-side-link{act}" href="{rel}category/{k}.html"><span class="ai-radar-side-label">{cat_icon(k, "ai-radar-side-glyph")}{esc(l)}</span>'
            f'<span class="ai-radar-count">{cat_count.get(k, 0)}</span></a>'
        )
    parts.append('</div>')
    if agent_list:
        parts.append(f'<div class="ai-radar-side-section"><div class="ai-radar-side-title">常用工具</div>')
        for k, n in agent_list:
            act = ' is-active' if active == f'agent/{k}' else ''
            parts.append(
                f'<a class="ai-radar-side-link{act}" href="{rel}agent/{k}.html"><span>{esc(agent_label(k))}</span>'
                f'<span class="ai-radar-count">{n}</span></a>'
            )
        parts.append('</div>')
    updated = ''
    latest = max([a.get('date', '') for a in articles] or [''])
    if latest:
        updated = f' · 最近更新 {esc(fmt_date(latest))}'
    parts.append(f'<div class="ai-radar-side-foot">每日自動更新{updated}<br>'
                 f'<button class="ai-radar-topbar-btn" data-ar-theme-toggle style="margin-top:6px">深色模式</button></div>')
    parts.append('</aside>')
    return '\n'.join(parts)


def mobilebar_html():
    return (
        '<div class="ai-radar-mobilebar">'
        '<a class="ai-radar-mobilebrand" href="../index.html" data-home-link>AI 實戰情報站</a>'
        '<div class="ai-radar-mobilelinks">'
        '<a class="ai-radar-mobilelink" href="../daily.html" data-daily-link>每日精選</a>'
        '<a class="ai-radar-mobilelink" href="../prompts.html" data-prompts-link>Prompt</a>'
        '<a class="ai-radar-mobilelink" href="../subscribe.html" data-sub-link>訂閱</a>'
        '</div></div>'
    )


def page(title, desc, rel, main_html, active, articles, extra_head='', embed=''):
    mb = (
        '<div class="ai-radar-mobilebar">'
        f'<a class="ai-radar-mobilebrand" href="{rel}index.html">{SITE_NAME}</a>'
        '<div class="ai-radar-mobilelinks">'
        f'<a class="ai-radar-mobilelink" href="{rel}daily.html">每日精選</a>'
        f'<a class="ai-radar-mobilelink" href="{rel}prompts.html">Prompt</a>'
        f'<a class="ai-radar-mobilelink" href="{rel}subscribe.html">訂閱</a>'
        '</div></div>'
    )
    canonical = SITE_URL + '/' + (title and '')
    return f'''<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<link rel="alternate" type="application/rss+xml" title="{SITE_NAME}" href="{rel}feed.xml">
<link rel="stylesheet" href="{rel}assets/style.css">
{extra_head}
</head>
<body>
<div class="ai-radar-root">
<div class="ai-radar-static-scroll">
<div class="ai-radar-shell">
{sidebar_html(rel, active, articles)}
<main class="ai-radar-main">
{mb}
{main_html}
</main>
</div>
</div>
</div>
<script src="{rel}assets/app.js"></script>
{embed}
</body>
</html>
'''


def wrap_title(title, max_units=17.0, max_lines=3):
    """SVG 封面標題換行：中文字算 1 單位、英數約 0.55。"""
    lines, cur, units = [], '', 0.0
    for ch in title:
        w = 0.55 if ord(ch) < 128 else 1.0
        if units + w > max_units and cur:
            lines.append(cur)
            cur, units = '', 0.0
            if len(lines) >= max_lines:
                break
        cur += ch
        units += w
    if cur and len(lines) < max_lines:
        lines.append(cur)
    if len(lines) == max_lines:
        rest = ''.join(lines)
        if len(rest) < len(title):
            lines[-1] = lines[-1][:-1] + '…'
    return lines


def svg_cover(a):
    c = cat_of(a.get('category'))
    c1, c2 = palette_of(a)
    sym = pick_symbol(a)
    sym_body = SYMBOLS.get(sym) or ICONS['other']
    pv = stable_hash((a.get('slug', '') or '') + 'svg') % 3
    if pv == 0:
        deco = f'<circle cx="1010" cy="490" r="260" fill="none" stroke="#fff" stroke-opacity="0.10" stroke-width="3"/><circle cx="1010" cy="490" r="180" fill="none" stroke="#fff" stroke-opacity="0.10" stroke-width="3"/>'
    elif pv == 1:
        deco = '<path d="M760 630 L1200 140" stroke="#fff" stroke-opacity="0.10" stroke-width="3"/><path d="M860 630 L1200 250" stroke="#fff" stroke-opacity="0.10" stroke-width="3"/><path d="M960 630 L1200 360" stroke="#fff" stroke-opacity="0.10" stroke-width="3"/>'
    else:
        deco = ''.join(f'<circle cx="{x}" cy="{y}" r="3" fill="#fff" fill-opacity="0.22"/>' for x in range(760, 1180, 60) for y in range(90, 600, 60))
    title = a.get('title', '')
    lines = wrap_title(title, 17.0, 3)
    fs = 60 if len(lines) <= 2 else 52
    lh = int(fs * 1.32)
    y0 = 360 if len(lines) <= 2 else 318
    tspans = ''.join(
        f'<tspan x="72" dy="{0 if i == 0 else lh}">{esc(line)}</tspan>' for i, line in enumerate(lines)
    )
    ag = agent_label(a.get('agent'))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630" role="img" aria-label="{esc(title)}">
<defs>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{c1}"/>
<stop offset="1" stop-color="{c2}"/>
</linearGradient>
</defs>
<rect width="1200" height="630" fill="url(#g)"/>
{deco}
<g transform="translate(820 300) scale(12.5)" fill="none" stroke="#FFFFFF" stroke-opacity="0.16" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">{sym_body}</g>
<text x="72" y="110" font-family="ui-monospace, Menlo, monospace" font-size="26" font-weight="700" letter-spacing="4" fill="#FFFFFF" fill-opacity="0.92">{esc(c['en'])}</text>
<rect x="{1200 - 72 - max(120, len(ag) * 17 + 44)}" y="76" width="{max(120, len(ag) * 17 + 44)}" height="46" rx="23" fill="#FFFFFF" fill-opacity="0.16" stroke="#FFFFFF" stroke-opacity="0.25"/>
<text x="{1200 - 72 - max(120, len(ag) * 17 + 44) / 2:.0f}" y="107" text-anchor="middle" font-family="system-ui, 'PingFang TC', 'Noto Sans TC', sans-serif" font-size="24" font-weight="600" fill="#FFFFFF">{esc(ag)}</text>
<text font-family="'PingFang TC', 'Noto Sans TC', 'Microsoft JhengHei', sans-serif" font-size="{fs}" font-weight="800" fill="#FFFFFF">{tspans.replace('<tspan x="72" dy="0">', f'<tspan x="72" y="{y0}">', 1)}</text>
<text x="72" y="574" font-family="system-ui, 'PingFang TC', sans-serif" font-size="26" fill="#FFFFFF" fill-opacity="0.85">{SITE_NAME} · 每天更新的 AI Agent 實戰案例</text>
</svg>
'''


def build():
    articles = read_json('articles.json', [])
    digest = read_json('digest.json', None)
    digests = read_json('digests.json', [])
    news = read_json('news.json', {'sources': [], 'items': []})
    by_slug = {a['slug']: a for a in articles}
    # 新到舊（同一天精選優先）
    articles_sorted = sorted(articles, key=lambda a: (a.get('date', ''), 1 if a.get('featured') else 0), reverse=True)

    # ---- 首頁 ----
    cat_count = {}
    for a in articles:
        cat_count[a.get('category')] = cat_count.get(a.get('category'), 0) + 1
    chips = [f'<a class="ai-radar-chip is-active" href="index.html">全部</a>']
    for k, l, e, b, c1, c2, mk in CATEGORIES:
        chips.append(f'<a class="ai-radar-chip" href="category/{k}.html">{esc(l)}<span class="ai-radar-chip-count">{cat_count.get(k, 0)}</span></a>')
    used_agents = len(set(a.get('agent') for a in articles if a.get('agent')))
    prompt_count = len([a for a in articles if (a.get('prompt') or '').strip()])
    cats_used = len(set(a.get('category') for a in articles))
    banner = ''
    if digest:
        banner = (
            '<div class="ai-radar-daily-banner">'
            '<div class="ai-radar-daily-banner-main">'
            f'<div class="ai-radar-daily-banner-kicker">每日精選 · {esc(digest.get("issueDate", ""))}</div>'
            f'<div class="ai-radar-daily-banner-title">{esc(digest.get("title", ""))}</div>'
            f'<p class="ai-radar-daily-banner-intro">{esc(digest.get("intro", ""))}</p>'
            '</div>'
            '<a class="ai-radar-btn ai-radar-btn-primary" href="daily.html">看今日精選 →</a>'
            '</div>'
        )
    tiles = []
    for k, l, e, b, c1, c2, mk in CATEGORIES:
        tiles.append(
            f'<a class="ai-radar-catcard" href="category/{k}.html">'
            f'<span class="ai-radar-catcard-icon" style="background:linear-gradient(135deg, {c1}, {c2})">{cat_icon(k, "ai-radar-catcard-glyph")}</span>'
            f'<span class="ai-radar-catcard-body"><span class="ai-radar-catcard-top">'
            f'<span class="ai-radar-catcard-name">{esc(l)}</span>'
            f'<span class="ai-radar-catcard-count">{cat_count.get(k, 0)} 則</span></span>'
            f'<span class="ai-radar-catcard-blurb">{esc(b)}</span></span></a>'
        )
    catgrid = (
        '<div class="ai-radar-section-head"><h2 class="ai-radar-h2">主題分類</h2>'
        f'<span class="ai-radar-section-sub">{len(CATEGORIES)} 個分類 · 依用途整理</span></div>'
        f'<div class="ai-radar-catgrid">{"".join(tiles)}</div>'
    )
    taskgrid = taskgrid_html(cat_count)
    bench_teaser = (
        '<section class="ai-radar-bm-teaser">'
        '<div class="ai-radar-bm-teaser-copy"><div class="ai-radar-section-kicker">WHY US & BENCHMARK</div>'
        '<h2 class="ai-radar-h2">不是另一個 AI 工具大全，而是可執行的實戰案例庫</h2>'
        '<p>我們對標 TheAI 學院、WaytoAGI、Prompts AI 指令庫與國際目錄，但走的是不一樣的路：每一則都有真實來源、完整做法，以及可以直接複製的 Prompt。</p></div>'
        '<a class="ai-radar-btn ai-radar-btn-ghost" href="benchmark.html">看完整對標與差異化 →</a>'
        '</section>'
    )
    shortcuts = (
        '<section class="ai-radar-shortcuts">'
        '<a class="ai-radar-shortcut" href="tools.html"><strong>AI 工具目錄</strong><span>' + str(used_agents) + ' 種工具，看每個工具真的被拿來做什麼</span></a>'
        '<a class="ai-radar-shortcut" href="ranking.html"><strong>排行榜</strong><span>工具與主題收錄排行、最新上架</span></a>'
        '<a class="ai-radar-shortcut" href="generator.html"><strong>Prompt 產生器</strong><span>選身分與目標，組出可直接用的 Prompt</span></a>'
        '</section>'
    )
    hero_art = (
        '<div class="ai-radar-hero-art" aria-hidden="true">'
        f'<span class="ai-radar-hero-chip ai-radar-hero-chip-a" style="background:linear-gradient(135deg, {cat_of("money")["c1"]}, {cat_of("money")["c2"]})">{cat_icon("money", "ai-radar-hero-glyph")}</span>'
        f'<span class="ai-radar-hero-chip ai-radar-hero-chip-b" style="background:linear-gradient(135deg, {cat_of("creative")["c1"]}, {cat_of("creative")["c2"]})">{cat_icon("creative", "ai-radar-hero-glyph")}</span>'
        f'<span class="ai-radar-hero-chip ai-radar-hero-chip-c" style="background:linear-gradient(135deg, {cat_of("software")["c1"]}, {cat_of("software")["c2"]})">{cat_icon("software", "ai-radar-hero-glyph")}</span>'
        '</div>'
    )
    featured_picks = [a for a in articles_sorted if a.get('featured')][:3]
    featured_block = ''
    if featured_picks:
        featured_block = (
            '<section class="ai-radar-featured">'
            '<div class="ai-radar-section-head"><h2 class="ai-radar-h2">精選焦點</h2>'
            '<span class="ai-radar-section-sub">編輯推薦 · 看了就能跟著做</span></div>'
            f'<div class="ai-radar-featured-grid">{"".join(feature_html(a) for a in featured_picks)}</div>'
            '</section>'
        )
    news_items = news.get('items', []) if isinstance(news, dict) else []
    radar_strip = ''
    if news_items:
        links = ''.join(
            '<a class="ai-radar-radar-item" href="' + esc(it.get('link', '#')) + '" target="_blank" rel="noopener noreferrer">'
            '<span class="ai-radar-radar-source">' + esc(it.get('source', '')) + '</span>'
            '<span class="ai-radar-radar-title">' + esc(clip(it.get('title', ''), 54)) + '</span></a>'
            for it in news_items[:4]
        )
        radar_strip = (
            '<section class="ai-radar-radar"><div class="ai-radar-section-head"><h2 class="ai-radar-h2">今日 AI 雷達</h2>'
            '<a class="ai-radar-section-link" href="news.html">看更多最新情報 →</a></div>'
            '<div class="ai-radar-radar-grid">' + links + '</div></section>'
        )
    home_main = f'''
<div class="ai-radar-main-inner">
<header class="ai-radar-hero">
<div class="ai-radar-hero-kicker">AI USE CASES · 實戰技能與 PROMPT 情報站</div>
<h1 class="ai-radar-hero-title">{SITE_NAME}</h1>
<p class="ai-radar-hero-slogan">讓 AI 替你多做一點，<strong>每日進步 1%</strong></p>
<p class="ai-radar-hero-lead">不是 AI 工具大全，而是每天更新的 AI 實戰技能與 Prompt 情報站：收錄公開分享的 MUSE、Claude Code 等真實案例，整理成繁體中文的「做了什麼、怎麼做、要注意什麼」，還有可以直接複製的 Prompt。免費訂閱電子報，就能在網頁內閱讀全文。</p>
<div class="ai-radar-hero-stats"><span class="ai-radar-stat"><strong>{len(articles)}</strong> 則實戰案例</span><span class="ai-radar-stat"><strong>{cats_used}</strong> 個分類</span><span class="ai-radar-stat"><strong>{used_agents}</strong> 種工具</span><span class="ai-radar-stat"><strong>{prompt_count}</strong> 組 Prompt</span><span class="ai-radar-stat"><strong>每日</strong>更新</span></div>
{hero_art}
</header>
{banner}
{radar_strip}
{taskgrid}
{shortcuts}
{featured_block}
{bench_teaser}
{catgrid}
<div class="ai-radar-toolbar">
<div class="ai-radar-search">
<input class="ai-radar-search-input" id="arSearch" type="search" placeholder="搜尋案例、工具或關鍵字，例如「客服」「OpenClaw」「省錢」">
<button type="button" class="ai-radar-search-clear" id="arSearchClear" style="display:none">清除</button>
</div>
<div class="ai-radar-tabs" role="tablist">
<button type="button" role="tab" aria-selected="true" class="ai-radar-tab is-active" data-ar-sort="new">最新</button>
<button type="button" role="tab" aria-selected="false" class="ai-radar-tab" data-ar-sort="top">精選</button>
</div>
</div>
<div class="ai-radar-result-line" id="arResult">共 {len(articles)} 則案例</div>
<div class="ai-radar-grid" id="arGrid">{''.join(card_html(a) for a in articles_sorted)}</div>
<div class="ai-radar-empty" id="arEmpty" style="display:none"><div class="ai-radar-empty-title">找不到符合的案例</div><p>換個關鍵字試試，或從上面的分類挑一個。</p></div>
<footer class="ai-radar-foot">資料整理自公開分享的 AI Agent 案例，每篇都附原文連結。每日自動更新。</footer>
</div>'''
    embed_json = (
        '<script id="articles-data" type="application/json">'
        + json.dumps(articles_sorted, ensure_ascii=False).replace('</', '<\\/')
        + '</script>'
    )
    write('index.html', page(f'{SITE_TAGLINE}｜{SITE_NAME}｜真實案例與可複製 Prompt',
                             '不是 AI 工具大全，而是每天更新的 AI 實戰技能與 Prompt 情報站：整理 MUSE、Claude Code 等真實案例的完整做法、注意事項與可直接複製的 Prompt。免費訂閱電子報就能在網頁內閱讀全文。',
                             '', home_main, 'home', articles, embed=embed_json))

    # ---- 文章頁 ----
    for a in articles:
        slug = a['slug']
        c = cat_of(a.get('category'))
        rel = '../'
        related = [x for x in articles_sorted if x['slug'] != slug and (x.get('category') == a.get('category') or x.get('agent') == a.get('agent'))][:4]
        meta_html = (
            f'<div class="ai-radar-article-meta">'
            f'<a class="ai-radar-tag-link" href="{rel}category/{c["key"]}.html">{esc(c["label"])}</a>'
            f'<a class="ai-radar-tag-link" href="{rel}agent/{a.get("agent", "other")}.html">{esc(agent_label(a.get("agent")))}</a>'
            f'<span class="ai-radar-dot">·</span><span>{esc(fmt_date(a.get("date", "")))}</span>'
            + (f'<span class="ai-radar-dot">·</span><span>整理自 {esc(a.get("sourceName", ""))}</span>' if a.get('sourceName') else '')
            + '</div>'
        )
        related_html = ''
        if related:
            related_html = (
                '<section class="ai-radar-related"><div class="ai-radar-section-kicker">MORE LIKE THIS</div>'
                '<h2 class="ai-radar-h2">相關案例</h2><div class="ai-radar-grid ai-radar-grid-related">'
                + ''.join(card_html(x, rel) for x in related) + '</div></section>'
            )
        source_link = ''
        if a.get('sourceUrl'):
            source_link = f'<p class="ai-radar-source-line">原文出處：<a class="ai-radar-foot-link" href="{esc(a["sourceUrl"])}" target="_blank" rel="noopener noreferrer">{esc(a.get("sourceName") or "原文連結")} ↗</a></p>'
        full_html = ''
        gate_html = ''
        if has_full(a):
            secs = []
            if a.get('what'):
                secs.append(f'<section class="ai-radar-full-sec"><h2 class="ai-radar-h2">做了什麼</h2>{paras(a.get("what"))}</section>')
            if a.get('how'):
                secs.append(f'<section class="ai-radar-full-sec"><h2 class="ai-radar-h2">怎麼做到的</h2>{paras(a.get("how"))}</section>')
            if a.get('worth'):
                secs.append(f'<section class="ai-radar-full-sec"><h2 class="ai-radar-h2">結果如何、要注意什麼</h2>{paras(a.get("worth"))}</section>')
            if a.get('prompt'):
                secs.append(
                    '<section class="ai-radar-full-sec"><div class="ai-radar-section-kicker">KEY PROMPT</div>'
                    f'<h2 class="ai-radar-h2">最關鍵的提示詞</h2>{prompt_box(a.get("prompt"), a.get("promptEn"), slug)}'
                    '<p class="ai-radar-locked-note">把括號 [ ] 裡的內容換成你的情況，就能直接貼進 '
                    f'{esc(agent_label(a.get("agent")))} 使用。</p></section>'
                )
            full_html = (
                '<div class="ai-radar-full" data-ar-full>'
                '<div class="ai-radar-unlocked-note">✓ 已訂閱電子報，以下為完整內容</div>'
                + ''.join(secs) + source_link + '</div>'
            )
            gate_html = (
                '<div class="ai-radar-gate" data-ar-gate>'
                '<div class="ai-radar-locked-badge">免費訂閱電子報 · 網頁內閱讀全文</div>'
                '<h2 class="ai-radar-h2">訂閱後，這一頁直接看完整做法與關鍵提示詞</h2>'
                '<p class="ai-radar-para">留下 Email 免費訂閱每日電子報，馬上解鎖這篇的完整說明、注意事項與可複製的 Prompt。</p>'
                '<div class="ai-radar-gate-facts">'
                f'<div class="ai-radar-gate-fact"><span class="ai-radar-gate-fact-label">使用的工具</span><strong>{esc(agent_label(a.get("agent")))}</strong></div>'
                f'<div class="ai-radar-gate-fact"><span class="ai-radar-gate-fact-label">最關鍵的提示詞</span><span>{esc(clip(a.get("prompt"), 64))}</span></div>'
                '</div>'
                '<ul class="ai-radar-locked-list">'
                '<li><strong>做了什麼</strong>：完整的操作過程與工具設定</li>'
                '<li><strong>怎麼做到的</strong>：使用的插件、步驟與實際做法</li>'
                '<li><strong>結果如何、要注意什麼</strong>：真的跑出什麼成果、踩過的坑與限制</li>'
                '<li><strong>可複製的 Prompt</strong>：繁體中文版＋英文原文</li>'
                '</ul>'
                + subscribe_form()
                + '<p class="ai-radar-locked-note">免費訂閱、隨時可退訂。送出後這台裝置會記住並解鎖全站全文，同時打開寄給 ai5888@muse.ai 的訂閱信。</p>'
                '</div>'
            )
        else:
            full_html = f'<div class="ai-radar-locked"><p class="ai-radar-para">這一則的完整整理還在補上，先看原文出處。</p>{source_link}</div>'
        article_main = f'''
<div class="ai-radar-main-inner ai-radar-article">
<div class="ai-radar-article-top"><a class="ai-radar-back" href="{rel}index.html">← 回全部案例</a></div>
{meta_html}
<h1 class="ai-radar-h1 ai-radar-article-title">{esc(a["title"])}</h1>
<p class="ai-radar-article-lead">{esc(a.get("summary", ""))}</p>
{cover_html(a, size="lg")}
{gate_html}
{full_html}
{related_html}
<footer class="ai-radar-foot">想收到最新的 AI 教學與情報？<a href="{rel}subscribe.html">訂閱每日精選</a></footer>
</div>'''
        extra_head = f'<link rel="canonical" href="{SITE_URL}/article/{slug}.html">\n<meta property="og:image" content="{SITE_URL}/covers/{slug}.svg">'
        write(f'article/{slug}.html', page(f'{a["title"]}｜{SITE_NAME}', a.get('summary', '')[:150], rel, article_main,
                                             f'category/{c["key"]}', articles, extra_head=extra_head))
        write(f'covers/{slug}.svg', svg_cover(a))

    # ---- 分類頁 ----
    for k, l, e, b, c1, c2, mk in CATEGORIES:
        items = [a for a in articles_sorted if a.get('category') == k]
        grid = ''.join(card_html(a, '../') for a in items) if items else '<div class="ai-radar-empty"><div class="ai-radar-empty-title">這個分類還沒有案例</div><p>每日更新會自動補上新的。</p></div>'
        main = f'''
<div class="ai-radar-main-inner">
<header class="ai-radar-cathero" style="background:linear-gradient(135deg, {c1}, {c2})">
<div class="ai-radar-crumb"><a class="ai-radar-crumb-link" href="../index.html">全部案例</a><span class="ai-radar-dot">/</span><span>分類</span></div>
<div class="ai-radar-cathero-kicker">{esc(e)}</div>
<h1 class="ai-radar-cathero-title">{esc(l)}</h1>
<p class="ai-radar-cathero-lead">{esc(b)}，每一則都是別人真的跑過的 AI 實戰案例。</p>
</header>
<div class="ai-radar-result-line">共 {len(items)} 則案例</div>
<div class="ai-radar-grid">{grid}</div>
<footer class="ai-radar-foot">資料整理自公開分享的 AI Agent 案例。每日自動更新。</footer>
</div>'''
        write(f'category/{k}.html', page(f'{l}｜{SITE_NAME}', f'{b}：別人真的跑過的 AI Agent 實戰案例整理。', '../', main, f'category/{k}', articles))

    # ---- 工具頁 ----
    agent_keys = sorted(set(a.get('agent', 'other') for a in articles))
    for k in agent_keys:
        items = [a for a in articles_sorted if a.get('agent', 'other') == k]
        label = agent_label(k)
        grid = ''.join(card_html(a, '../') for a in items)
        main = f'''
<div class="ai-radar-main-inner">
<header class="ai-radar-cathero" style="background:linear-gradient(135deg, {CAT['other']['c1']}, {CAT['other']['c2']})">
<div class="ai-radar-crumb"><a class="ai-radar-crumb-link" href="../index.html">全部案例</a><span class="ai-radar-dot">/</span><span>工具</span></div>
<div class="ai-radar-cathero-kicker">AI AGENT TOOL</div>
<h1 class="ai-radar-cathero-title">{esc(label)}</h1>
<p class="ai-radar-cathero-lead">用 {esc(label)} 做出來的真實案例整理，附原文連結與可直接複製的 Prompt。</p>
</header>
<div class="ai-radar-result-line">共 {len(items)} 則案例</div>
<div class="ai-radar-grid">{grid}</div>
<footer class="ai-radar-foot">資料整理自公開分享的 AI Agent 案例。每日自動更新。</footer>
</div>'''
        write(f'agent/{k}.html', page(f'{label}｜{SITE_NAME}', f'用 {label} 做出來的 AI Agent 實戰案例整理。', '../', main, f'agent/{k}', articles))

    # ---- 每日精選 ----
    rows = []
    if digest:
        for i, s in enumerate(digest.get('slugs', [])):
            a = by_slug.get(s)
            if not a:
                continue
            c = cat_of(a.get('category'))
            rows.append(f'''
<div class="ai-radar-daily-row">
<a class="ai-radar-daily-cover-wrap" href="article/{a["slug"]}.html">{cover_html(a, size='sm')}</a>
<div class="ai-radar-daily-body">
<div class="ai-radar-daily-kicker"><span class="ai-radar-daily-num">{i + 1:02d}</span><span>{esc(c["label"])}</span><span class="ai-radar-dot">·</span><span>{esc(agent_label(a.get("agent")))}</span><span class="ai-radar-dot">·</span><span>{esc(fmt_date(a.get("date", "")))}</span></div>
<a class="ai-radar-daily-title" href="article/{a["slug"]}.html">{esc(a["title"])}</a>
<p class="ai-radar-daily-summary">{esc(a.get("summary", ""))}</p>
{f'<p class="ai-radar-daily-what"><strong>做了什麼：</strong>{esc(clip(a.get("what"), 110))}</p>' if a.get('what') else ''}
{f'<p class="ai-radar-daily-what"><strong>關鍵 Prompt：</strong>{esc(clip(a.get("prompt"), 80))}</p>' if a.get('prompt') else ''}
<a class="ai-radar-daily-more" href="article/{a["slug"]}.html">看完整做法與 Prompt →</a>
</div>
</div>''')
    archive = ''
    if len(digests) > 1:
        lis = ''.join(
            f'<li class="ai-radar-archive-item"><span class="ai-radar-archive-date">{esc(d.get("issueDate", ""))}</span>'
            f'<span class="ai-radar-archive-title">{esc(d.get("title", ""))}</span>'
            f'<span class="ai-radar-archive-count">{len(d.get("slugs", []))} 則</span></li>'
            for d in digests
        )
        archive = f'<section class="ai-radar-archive"><div class="ai-radar-section-kicker">ARCHIVE</div><h2 class="ai-radar-h2">歷來期數</h2><ul class="ai-radar-archive-list">{lis}</ul></section>'
    if digest and rows:
        issue_html = f'''
<div class="ai-radar-issue">
<div class="ai-radar-issue-date">{esc(digest.get("issueDate", ""))}</div>
<h2 class="ai-radar-issue-title">{esc(digest.get("title", ""))}</h2>
<p class="ai-radar-issue-intro">{esc(digest.get("intro", ""))}</p>
</div>
<div class="ai-radar-daily-locked"><span>免費訂閱電子報，就能在網頁內閱讀每則的完整做法、注意事項與 Prompt。</span><a class="ai-radar-btn ai-radar-btn-primary ai-radar-btn-sm" href="subscribe.html">免費訂閱</a></div>
<div class="ai-radar-daily-list">{''.join(rows)}</div>'''
        daily_embed = (
            '<script id="digest-data" type="application/json">'
            + json.dumps({
                'issueDate': digest.get('issueDate', ''),
                'title': digest.get('title', ''),
                'intro': digest.get('intro', ''),
                'articles': [by_slug[s] for s in digest.get('slugs', []) if s in by_slug],
            }, ensure_ascii=False).replace('</', '<\\/')
            + '</script>'
        )
    else:
        issue_html = '<div class="ai-radar-empty"><div class="ai-radar-empty-title">今天還沒有新的精選</div><p>每日更新，先去看看全部的案例吧。</p></div>'
        daily_embed = ''
    daily_main = f'''
<div class="ai-radar-main-inner">
<header class="ai-radar-page-head">
<div class="ai-radar-section-kicker">DAILY PICKS</div>
<h1 class="ai-radar-h1">每日精選</h1>
<p class="ai-radar-lead">每日進步 1%：從最新整理的案例裡挑出今天最值得看的幾則。每天花五分鐘看這一頁，就掌握最新的 AI 實戰做法。</p>
</header>
{issue_html}
{archive}
<footer class="ai-radar-foot">想每天收到這份精選？<a href="subscribe.html">到訂閱頁看看</a></footer>
</div>'''
    write('daily.html', page(f'每日精選｜{SITE_NAME}', '每日更新：今天最值得看的 AI Agent 實戰案例。', '', daily_main, 'daily', articles, embed=daily_embed))

    # ---- 今日 AI 雷達 ----
    write('news.html', page(f'今日 AI 雷達｜{SITE_NAME}',
                            '每天自動整理 TheAI 學院、AI郵報、Prompts AI 指令庫的最新公開內容與連結。',
                            '', news_main(news), 'news', articles))

    # ---- Prompt 技能庫 ----
    write('prompts.html', page(f'Prompt 技能庫｜{SITE_NAME}',
                              '從真實 AI 實戰案例抽出的可直接複製 Prompt，依用途分類；免費訂閱電子報解鎖全站完整 Prompt。',
                              '', prompts_main(articles), 'prompts', articles))

    # ---- 對標與差異化 ----
    write('benchmark.html', page(f'對標與差異化｜{SITE_NAME}',
                                '我們對標 TheAI 學院、WaytoAGI、Prompts AI 指令庫與國外 AI Agent 目錄，說明差異化定位、來源策略與成長路線。',
                                '', benchmark_main(articles), 'benchmark', articles))

    # ---- AI 工具目錄 ----
    write('tools.html', page(f'AI 工具目錄｜{SITE_NAME}',
                            '照工具整理站內 AI 實戰案例：看每個工具真的被拿來做什麼、做到什麼程度、有哪些可複製的 Prompt。',
                            '', tools_main(articles), 'tools', articles))

    # ---- 排行榜 ----
    write('ranking.html', page(f'排行榜｜{SITE_NAME}',
                              '依站內收錄案例數排序的 AI 工具與主題排行榜，還有最新上架案例。',
                              '', ranking_main(articles), 'ranking', articles))

    # ---- Prompt 產生器 ----
    write('generator.html', page(f'Prompt 產生器｜{SITE_NAME}',
                                '選身分、目標、語氣與輸出格式，產生可直接複製的繁體中文 Prompt。',
                                '', generator_main(articles), 'generator', articles))

    # ---- 學習路徑 ----
    write('learn.html', page(f'學習路徑｜{SITE_NAME}',
                            '第一次來不知道從哪開始？照這 6 步走，從認識工具、看案例、複製 Prompt，到訂閱每日精選。',
                            '', learn_main(articles), 'learn', articles))

    # ---- AI 詞彙表 ----
    write('glossary.html', page(f'AI 詞彙表｜{SITE_NAME}',
                               '用白話解釋 AI Agent、Prompt、MCP、RAG、Token 等常見名詞。',
                               '', glossary_main(articles), 'glossary', articles))

    # ---- 技能包專題 ----
    write('packs.html', page(f'技能包專題｜{SITE_NAME}',
                            '把同一個主題的 AI 實戰案例收在一起，一次看懂工具怎麼用、有哪些 Prompt 可以直接抄。',
                            '', packs_main(articles), 'packs', articles))
    for pack in PACKS:
        write('pack/' + pack['slug'] + '.html', page(f'{pack["title"]}｜技能包｜{SITE_NAME}',
                                                     pack['blurb'], '../', pack_page_main(pack, articles), 'packs', articles))

    # ---- 投稿與共學 ----
    write('join.html', page(f'投稿與共學｜{SITE_NAME}',
                           '分享你的 AI 實戰案例、訂閱每日精選，或從技能包開始一起做。',
                           '', join_main(articles), 'join', articles))

    # ---- 免費訂閱電子報 ----
    sub_main = f'''
<div class="ai-radar-main-inner">
<header class="ai-radar-page-head">
<div class="ai-radar-section-kicker">FREE NEWSLETTER</div>
<h1 class="ai-radar-h1">免費訂閱電子報</h1>
<p class="ai-radar-lead">{SLOGAN}：留下 Email 免費訂閱每日電子報，就能在網頁內閱讀每一則案例的完整做法、注意事項與可複製的 Prompt。</p>
</header>
<div class="ai-radar-plans">
<div class="ai-radar-plan ai-radar-plan-featured">
<div class="ai-radar-plan-badge">免費</div>
<div class="ai-radar-plan-name">每日精選電子報</div>
<ul class="ai-radar-plan-list"><li>訂閱後在網頁內閱讀全站全文：做了什麼、怎麼做到、結果如何、要注意什麼</li><li>每一則都附最關鍵的 Prompt：繁體中文版＋英文原文，可直接複製；另有 Prompt 技能庫可依用途搜尋</li><li>每日精選：每天挑出最值得看的幾則實戰案例（MUSE、Claude Code 等）</li><li>隨時可以退訂，不會寄廣告</li></ul>
<div class="ai-radar-subscribed-box">✓ 你已經訂閱了，全站全文已解鎖。<a class="ai-radar-foot-link" href="index.html">去挑一篇開始讀 →</a></div>
<div class="ai-radar-subscribe-wrap">
{subscribe_form()}
</div>
<p class="ai-radar-plan-note">請輸入正確的 Email 並再確認一次；檢查通過後會解鎖全站全文，並同時開好一封寄給 ai5888@muse.ai 的訂閱信，按「送出」就完成訂閱。</p>
</div>
</div>
<footer class="ai-radar-foot">資料整理自公開分享的 AI Agent 案例，每篇都附原文連結。每日自動更新。</footer>
</div>'''
    write('subscribe.html', page(f'免費訂閱電子報｜{SITE_NAME}', '免費訂閱 AI 實戰情報站電子報：訂閱後在網頁內閱讀每則 AI 實戰案例的完整做法與可複製的 Prompt。', '', sub_main, 'subscribe', articles))

    # ---- 每日給 Muse 的信件資料 ----
    digest_articles = []
    if digest:
        for s in digest.get('slugs', []):
            a = by_slug.get(s)
            if a:
                digest_articles.append({
                    'title': a.get('title', ''),
                    'summary': a.get('summary', ''),
                    'url': f'{SITE_URL}/article/{a["slug"]}.html',
                    'category': cat_of(a.get('category'))['label'],
                    'agent': agent_label(a.get('agent')),
                })
    daily_email = {
        'generatedAt': int(datetime.now(timezone.utc).timestamp() * 1000),
        'date': (digest or {}).get('issueDate', datetime.now(timezone.utc).strftime('%Y-%m-%d')),
        'siteUrl': SITE_URL,
        'title': (digest or {}).get('title', '今日 AI 雷達'),
        'intro': (digest or {}).get('intro', ''),
        'digestArticles': digest_articles,
        'latestNews': news_items[:10],
    }
    write('data/daily_email.json', json.dumps(daily_email, ensure_ascii=False, indent=1))

    # ---- feed.xml ----
    items_xml = []
    for a in articles_sorted[:30]:
        try:
            dt = datetime.strptime(a.get('date', '')[:10], '%Y-%m-%d').replace(tzinfo=timezone.utc)
            pub = format_datetime(dt)
        except Exception:
            pub = format_datetime(datetime.now(timezone.utc))
        items_xml.append(
            '  <item>\n'
            f'    <title>{esc(a.get("title", ""))}</title>\n'
            f'    <link>{SITE_URL}/article/{a["slug"]}.html</link>\n'
            f'    <guid isPermaLink="true">{SITE_URL}/article/{a["slug"]}.html</guid>\n'
            f'    <pubDate>{pub}</pubDate>\n'
            f'    <category>{esc(cat_of(a.get("category"))["label"])}</category>\n'
            f'    <description>{esc(a.get("summary", ""))}</description>\n'
            '  </item>'
        )
    feed = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0"><channel>\n'
        f'  <title>{SITE_NAME}</title>\n'
        f'  <link>{SITE_URL}/</link>\n'
        '  <description>每天更新、別人真的跑過的 AI Agent 實戰案例（繁體中文）</description>\n'
        '  <language>zh-Hant</language>\n'
        + '\n'.join(items_xml) + '\n</channel></rss>\n'
    )
    write('feed.xml', feed)

    # ---- sitemap.xml ----
    urls = [f'{SITE_URL}/', f'{SITE_URL}/news.html', f'{SITE_URL}/daily.html', f'{SITE_URL}/prompts.html', f'{SITE_URL}/generator.html', f'{SITE_URL}/tools.html', f'{SITE_URL}/ranking.html', f'{SITE_URL}/learn.html', f'{SITE_URL}/packs.html', f'{SITE_URL}/glossary.html', f'{SITE_URL}/join.html', f'{SITE_URL}/benchmark.html', f'{SITE_URL}/subscribe.html']
    urls += [f'{SITE_URL}/pack/{p["slug"]}.html' for p in PACKS]
    urls += [f'{SITE_URL}/category/{k}.html' for k, *_ in CATEGORIES]
    urls += [f'{SITE_URL}/agent/{k}.html' for k in agent_keys]
    urls += [f'{SITE_URL}/article/{a["slug"]}.html' for a in articles_sorted]
    write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + '\n'.join(f'  <url><loc>{esc(u)}</loc></url>' for u in urls) + '\n</urlset>\n')
    write('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n')
    write('.nojekyll', '')
    print(f'built site: {len(articles)} articles, {len(agent_keys)} agent pages, digest={bool(digest)}')


if __name__ == '__main__':
    build()
