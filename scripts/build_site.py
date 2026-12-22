#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 實戰情報站（GitHub Pages 靜態網站）產生器。
讀 data/articles.json（只有標題與摘要的公開資料）與 data/digest.json，產出整個網站：
index.html、article/*.html、category/*.html、agent/*.html、daily.html、subscribe.html、
covers/*.svg、feed.xml、sitemap.xml、robots.txt。
跑法：python3 scripts/build_site.py   （在 repo 根目錄）
"""
import json
import os
import re
import sys
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape as esc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_NAME = 'AI 實戰情報站'
SITE_URL = os.environ.get('SITE_URL', 'https://brook606700.github.io/ai-usecases-zh').rstrip('/')
CUBE_URL = 'https://cubelv.com/p/airadar'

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

AGENTS = {
    'grok-bot': 'Grok Bot', 'claude-code': 'Claude Code', 'claude': 'Claude', 'openclaw': 'OpenClaw',
    'codex': 'Codex', 'n8n': 'n8n', 'chatgpt': 'ChatGPT', 'chatgpt-agent': 'ChatGPT Agent',
    'claude-cowork': 'Claude Cowork', 'meta-muse': 'Meta Muse', 'gemini': 'Gemini', 'cursor': 'Cursor',
    'hermes-agent': 'Hermes Agent', 'manus': 'Manus', 'replit-agent': 'Replit Agent',
    'perplexity-comet': 'Perplexity Comet', 'dots': 'Dots', 'claude-in-chrome': 'Claude in Chrome',
    'devin': 'Devin', 'github-copilot': 'GitHub Copilot', 'operator': 'Operator', 'make': 'Make',
    'lindy': 'Lindy', 'zapier-agents': 'Zapier Agents', 'claude-computer-use': 'Claude computer use',
    'alexa-plus': 'Alexa+', 'microsoft-scout': 'Microsoft Scout', 'other': '其他自訂 Agent',
}


def cat_of(key):
    return CAT.get(key) or CAT['other']


def agent_label(key):
    return AGENTS.get(key) or key or '其他自訂 Agent'


def fmt_date(d):
    m = re.match(r'^(\d{4})-(\d{2})-(\d{2})', d or '')
    return f'{int(m.group(2))} 月 {int(m.group(3))} 日' if m else (d or '')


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


def cover_style(category):
    c = cat_of(category)
    return f'background:linear-gradient(135deg, {c["c1"]}, {c["c2"]})'


def cover_html(a, size='', href=None, rel=''):
    c = cat_of(a.get('category'))
    cls = 'ai-radar-cover' + (f' ai-radar-cover-{size}' if size else '')
    inner = (
        f'<span class="ai-radar-cover-mark" aria-hidden="true">{esc(c["mark"])}</span>'
        f'<div class="ai-radar-cover-top"><span class="ai-radar-cover-cat">{esc(c["en"])}</span>'
        f'<span class="ai-radar-cover-agent">{esc(agent_label(a.get("agent")))}</span></div>'
        f'<div class="ai-radar-cover-title">{esc(a.get("title", ""))}</div>'
    )
    if href:
        return f'<a class="{cls}" style="{cover_style(a.get("category"))};text-decoration:none" href="{href}">{inner}</a>'
    return f'<div class="{cls}" style="{cover_style(a.get("category"))}">{inner}</div>'


def card_html(a, rel=''):
    href = f'{rel}article/{a["slug"]}.html'
    return (
        f'<a class="ai-radar-card" href="{href}">'
        f'{cover_html(a)}'
        f'<div class="ai-radar-card-body"><p class="ai-radar-card-summary">{esc(a.get("summary", ""))}</p>'
        f'<div class="ai-radar-card-meta"><span>{esc(agent_label(a.get("agent")))}</span>'
        f'<span class="ai-radar-dot">·</span><span>{esc(fmt_date(a.get("date", "")))}</span>'
        + ('<span class="ai-radar-pill">精選</span>' if a.get('featured') else '')
        + '</div></div></a>'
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
        f'<span class="ai-radar-brand-sub">每日精選 · 繁體中文</span></span></a>',
        f'<p class="ai-radar-tagline">每天整理最新、別人真的跑過的 AI Agent 實戰案例</p>',
        f'<div class="ai-radar-cta"><div class="ai-radar-cta-title">解鎖完整實戰</div>'
        f'<p class="ai-radar-cta-text">訂閱後看得到每則案例的做法、結果、注意事項與可複製的 Prompt 範本。</p>'
        f'<a class="ai-radar-btn ai-radar-btn-primary" href="{rel}subscribe.html">每月 8 點訂閱</a></div>',
        f'<nav class="ai-radar-nav" aria-label="主要導覽">'
        f'<a class="ai-radar-nav-item{" is-active" if active == "home" else ""}" href="{rel}index.html">全部案例</a>'
        f'<a class="ai-radar-nav-item{" is-active" if active == "daily" else ""}" href="{rel}daily.html">每日精選</a>'
        f'<a class="ai-radar-nav-item{" is-active" if active == "subscribe" else ""}" href="{rel}subscribe.html">訂閱方案</a>'
        f'</nav>',
        f'<div class="ai-radar-side-section"><div class="ai-radar-side-title">分類</div>',
    ]
    for k, l, e, b, c1, c2, mk in CATEGORIES:
        act = ' is-active' if active == f'category/{k}' else ''
        parts.append(
            f'<a class="ai-radar-side-link{act}" href="{rel}category/{k}.html"><span>{esc(l)}</span>'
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
    parts.append(f'<div class="ai-radar-side-foot">每天早上 6 點自動更新{updated}<br>'
                 f'<button class="ai-radar-topbar-btn" data-ar-theme-toggle style="margin-top:6px">深色模式</button></div>')
    parts.append('</aside>')
    return '\n'.join(parts)


def mobilebar_html():
    return (
        '<div class="ai-radar-mobilebar">'
        '<a class="ai-radar-mobilebrand" href="../index.html" data-home-link>AI 實戰情報站</a>'
        '<div class="ai-radar-mobilelinks">'
        '<a class="ai-radar-mobilelink" href="../daily.html" data-daily-link>每日精選</a>'
        '<a class="ai-radar-mobilelink" href="../subscribe.html" data-sub-link>訂閱</a>'
        '</div></div>'
    )


def page(title, desc, rel, main_html, active, articles, extra_head='', embed=''):
    mb = (
        '<div class="ai-radar-mobilebar">'
        f'<a class="ai-radar-mobilebrand" href="{rel}index.html">{SITE_NAME}</a>'
        '<div class="ai-radar-mobilelinks">'
        f'<a class="ai-radar-mobilelink" href="{rel}daily.html">每日精選</a>'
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
<stop offset="0" stop-color="{c['c1']}"/>
<stop offset="1" stop-color="{c['c2']}"/>
</linearGradient>
</defs>
<rect width="1200" height="630" fill="url(#g)"/>
<text x="1010" y="650" font-family="ui-monospace, Menlo, monospace" font-size="470" font-weight="800" fill="#FFFFFF" fill-opacity="0.14">{esc(c['mark'])}</text>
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
    used_agents = len([1 for a in articles if a.get('agent')])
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
            f'<span class="ai-radar-catcard-icon" style="background:linear-gradient(135deg, {c1}, {c2})">{esc(mk)}</span>'
            f'<span class="ai-radar-catcard-body"><span class="ai-radar-catcard-top">'
            f'<span class="ai-radar-catcard-name">{esc(l)}</span>'
            f'<span class="ai-radar-catcard-count">{cat_count.get(k, 0)} 則</span></span>'
            f'<span class="ai-radar-catcard-blurb">{esc(b)}</span></span></a>'
        )
    catgrid = (
        '<div class="ai-radar-section-head"><h2 class="ai-radar-h2">探索分類</h2>'
        f'<span class="ai-radar-section-sub">{len(CATEGORIES)} 個分類 · 依用途整理</span></div>'
        f'<div class="ai-radar-catgrid">{"".join(tiles)}</div>'
    )
    home_main = f'''
<div class="ai-radar-main-inner">
<header class="ai-radar-hero">
<div class="ai-radar-hero-kicker">AI USE CASES · 每日早上 6 點更新</div>
<h1 class="ai-radar-hero-title">{SITE_NAME}</h1>
<p class="ai-radar-hero-lead">每天掃描公開分享的 AI Agent 實戰案例，整理成繁體中文：做了什麼、結果如何、要注意什麼，還有可以馬上跟著用的 Prompt 範本。</p>
<div class="ai-radar-hero-stats"><span class="ai-radar-stat"><strong>{len(articles)}</strong> 則實戰案例</span><span class="ai-radar-stat"><strong>{cats_used}</strong> 個分類</span><span class="ai-radar-stat"><strong>{len(AGENTS)}</strong> 種工具</span><span class="ai-radar-stat"><strong>06:00</strong> 每天更新</span></div>
</header>
{banner}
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
<footer class="ai-radar-foot">資料整理自公開分享的 AI Agent 案例，每篇都附原文連結。每天早上 6 點自動更新。</footer>
</div>'''
    embed_json = (
        '<script id="articles-data" type="application/json">'
        + json.dumps(articles_sorted, ensure_ascii=False).replace('</', '<\\/')
        + '</script>'
    )
    write('index.html', page(f'{SITE_NAME}｜每天更新的 AI Agent 實戰案例',
                             '每天整理公開分享的 AI Agent 實戰案例：做了什麼、結果如何、要注意什麼，附可直接複製的 Prompt。',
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
        article_main = f'''
<div class="ai-radar-main-inner ai-radar-article">
<div class="ai-radar-article-top"><a class="ai-radar-back" href="{rel}index.html">← 回全部案例</a></div>
{meta_html}
<h1 class="ai-radar-h1 ai-radar-article-title">{esc(a["title"])}</h1>
<p class="ai-radar-article-lead">{esc(a.get("summary", ""))}</p>
{cover_html(a, size="lg")}
<div class="ai-radar-locked">
<div class="ai-radar-locked-badge">訂閱會員限定</div>
<h2 class="ai-radar-h2">完整做法、注意事項與 Prompt</h2>
<p class="ai-radar-para">公開頁只看得到標題與摘要。訂閱後在 CubeLV 打開「AI 實戰情報站」，就能看到每一則案例的：</p>
<ul class="ai-radar-locked-list">
<li><strong>做了什麼</strong>：完整的操作過程與工具設定</li>
<li><strong>結果如何</strong>：真的跑出什麼成果、花了多少時間或錢</li>
<li><strong>要注意什麼</strong>：踩過的坑與限制</li>
<li><strong>可複製的 Prompt</strong>：繁體中文版＋英文原文</li>
</ul>
<a class="ai-radar-btn ai-radar-btn-primary ai-radar-btn-lg" href="{CUBE_URL}" target="_blank" rel="noopener noreferrer">每月 8 點訂閱，解鎖全文</a>
<p class="ai-radar-locked-note">已經訂閱了？到 CubeLV 市集訂閱「{SITE_NAME}」，在 App 裡打開就會自動解鎖。</p>
</div>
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
        grid = ''.join(card_html(a, '../') for a in items) if items else '<div class="ai-radar-empty"><div class="ai-radar-empty-title">這個分類還沒有案例</div><p>每天早上 6 點會自動補上新的。</p></div>'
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
<footer class="ai-radar-foot">資料整理自公開分享的 AI Agent 案例。每天早上 6 點自動更新。</footer>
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
<footer class="ai-radar-foot">資料整理自公開分享的 AI Agent 案例。每天早上 6 點自動更新。</footer>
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
<a class="ai-radar-daily-more" href="article/{a["slug"]}.html">看摘要（完整做法限訂閱）→</a>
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
<div class="ai-radar-daily-locked"><span>公開頁只看得到標題與摘要。</span><a class="ai-radar-btn ai-radar-btn-primary ai-radar-btn-sm" href="{CUBE_URL}" target="_blank" rel="noopener noreferrer">每月 8 點訂閱看全文</a></div>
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
        issue_html = '<div class="ai-radar-empty"><div class="ai-radar-empty-title">今天還沒有新的精選</div><p>每天早上 6 點更新，先去看看全部的案例吧。</p></div>'
        daily_embed = ''
    daily_main = f'''
<div class="ai-radar-main-inner">
<header class="ai-radar-page-head">
<div class="ai-radar-section-kicker">DAILY PICKS</div>
<h1 class="ai-radar-h1">每日精選</h1>
<p class="ai-radar-lead">每天早上 6 點更新：從最新整理的案例裡挑出今天最值得看的幾則。每天花五分鐘看這一頁，就掌握最新的 AI 實戰做法。</p>
</header>
{issue_html}
{archive}
<footer class="ai-radar-foot">想每天收到這份精選？<a href="subscribe.html">到訂閱頁看看</a></footer>
</div>'''
    write('daily.html', page(f'每日精選｜{SITE_NAME}', '每天早上 6 點更新：今天最值得看的 AI Agent 實戰案例。', '', daily_main, 'daily', articles, embed=daily_embed))

    # ---- 訂閱頁 ----
    sub_main = f'''
<div class="ai-radar-main-inner">
<header class="ai-radar-page-head">
<div class="ai-radar-section-kicker">SUBSCRIPTION</div>
<h1 class="ai-radar-h1">訂閱方案</h1>
<p class="ai-radar-lead">公開頁看得到標題與摘要；訂閱後看得到每一則案例的完整做法、結果、注意事項與可複製的 Prompt 範本。</p>
</header>
<div class="ai-radar-plans">
<div class="ai-radar-plan">
<div class="ai-radar-plan-name">免費瀏覽</div>
<div class="ai-radar-plan-price">0 點</div>
<ul class="ai-radar-plan-list"><li>每則案例的標題與摘要</li><li>每日精選的標題與摘要</li><li>分類、工具標籤與原文來源</li></ul>
</div>
<div class="ai-radar-plan ai-radar-plan-featured">
<div class="ai-radar-plan-badge">推薦</div>
<div class="ai-radar-plan-name">完整訂閱</div>
<div class="ai-radar-plan-price">8 點<span class="ai-radar-plan-per">／月</span></div>
<ul class="ai-radar-plan-list"><li>全部案例的完整內容：做了什麼、結果如何、要注意什麼</li><li>每一則的可複製 Prompt（繁體中文＋英文原文）</li><li>每天 6 點更新的每日精選，在 App 裡打開就能讀全文</li><li>不定期新增的分類與工具案例，一律解鎖</li></ul>
<a class="ai-radar-btn ai-radar-btn-primary ai-radar-btn-lg" href="{CUBE_URL}" target="_blank" rel="noopener noreferrer">到 CubeLV 市集訂閱</a>
<p class="ai-radar-plan-note">在 CubeLV 市集搜尋「{SITE_NAME}」，選每月訂閱即可。</p>
</div>
</div>
<footer class="ai-radar-foot">資料整理自公開分享的 AI Agent 案例，每篇都附原文連結。每天早上 6 點自動更新。</footer>
</div>'''
    write('subscribe.html', page(f'訂閱方案｜{SITE_NAME}', '每月 8 點訂閱，解鎖每一則 AI 實戰案例的完整做法、注意事項與可複製的 Prompt。', '', sub_main, 'subscribe', articles))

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
    urls = [f'{SITE_URL}/', f'{SITE_URL}/daily.html', f'{SITE_URL}/subscribe.html']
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
