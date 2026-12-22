#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每日自動抄公開案例網站：
1. 讀 https://agentusecases.ai/feed.xml 看有哪些新案例
2. 新案例抓下來，解析標題、摘要、分類、工具、日期與原文連結
3. 用 Google 翻譯把標題與摘要翻成繁體中文
4. 寫進 data/articles.json，並把今天新增的做成新的每日精選（data/digest.json、data/digests.json）
之後 build_site.py 會把整個網站重新產生。
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from html import unescape as html_unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED_URL = 'https://agentusecases.ai/feed.xml'
SITE_BASE = 'https://agentusecases.ai'
UA = 'Mozilla/5.0 (compatible; AIRadarBot/1.0; +https://brook606700.github.io/ai-usecases-zh/)'
KNOWN_CATEGORIES = {'money', 'life', 'shopping', 'travel', 'operations', 'growth', 'research', 'creative', 'software', 'games', 'science'}
KNOWN_AGENTS = {
    'grok-bot', 'claude-code', 'claude', 'openclaw', 'codex', 'n8n', 'chatgpt', 'chatgpt-agent', 'claude-cowork',
    'meta-muse', 'gemini', 'cursor', 'hermes-agent', 'manus', 'replit-agent', 'perplexity-comet', 'dots',
    'claude-in-chrome', 'devin', 'github-copilot', 'operator', 'make', 'lindy', 'zapier-agents',
    'claude-computer-use', 'alexa-plus', 'microsoft-scout', 'other',
}
CAT_LABELS = {
    'money': '省錢與補助', 'life': '生活家務', 'shopping': '購物與代辦', 'travel': '旅遊與訂位',
    'operations': '工作與營運', 'growth': '業務、行銷與客服', 'research': '研究與知識', 'creative': '內容與創作',
    'software': '軟體與開發', 'games': '遊戲與模擬', 'science': '安全、科學與硬體',
}
TAIPEI = timezone(timedelta(hours=8))


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', errors='replace')


def txt(s):
    s = re.sub(r'<!--.*?-->', '', s or '', flags=re.S)
    s = re.sub(r'<[^>]+>', '', s)
    return html_unescape(s).strip().replace('\xa0', ' ')


def translate(text):
    text = (text or '').strip()
    if not text:
        return ''
    try:
        url = 'https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=zh-TW&dt=t&q=' + urllib.parse.quote(text)
        data = json.loads(fetch(url, timeout=20))
        out = ''.join(seg[0] for seg in data[0] if seg and seg[0])
        return out.strip() or text
    except Exception as e:  # 翻譯暫時失敗就留英文原文
        print(f'translate failed: {e}', file=sys.stderr)
        return text


def parse_feed(xml):
    items = []
    for m in re.finditer(r'<item>(.*?)</item>', xml, re.S):
        block = m.group(1)
        link = re.search(r'<link>(.*?)</link>', block, re.S)
        title = re.search(r'<title>(.*?)</title>', block, re.S)
        pub = re.search(r'<pubDate>(.*?)</pubDate>', block, re.S)
        desc = re.search(r'<description>(.*?)</description>', block, re.S)
        if not link:
            continue
        href = html_unescape(link.group(1).strip())
        sm = re.search(r'/use-case/([^/?#]+)', href)
        if not sm:
            continue
        items.append({
            'slug': sm.group(1),
            'link': href,
            'title': html_unescape(title.group(1).strip()) if title else '',
            'pubDate': pub.group(1).strip() if pub else '',
            'description': txt(desc.group(1)) if desc else '',
        })
    return items


def parse_case(slug):
    url = f'{SITE_BASE}/use-case/{slug}'
    s = fetch(url)
    ld = {}
    for m in re.finditer(r'<script type="application/ld\\+json">(.*?)</script>', s, re.S):
        try:
            d = json.loads(m.group(1))
            for g in d.get('@graph', []) if isinstance(d, dict) else []:
                if isinstance(g, dict) and g.get('@type') == 'Article':
                    ld = g
        except Exception:
            pass
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    title = txt(h1.group(1)) if h1 else ld.get('headline', '')
    summary = ld.get('description', '') or ''
    date = (ld.get('datePublished') or '')[:10]
    citation = ld.get('citation') or ld.get('isBasedOn') or ''
    if isinstance(citation, dict):
        citation = citation.get('url') or ''
    cat_slug, cat_label = '', ''
    m = re.search(r'itemListElement":.*?"name":"([^"]+)","item":"https://agentusecases\\.ai/category/([^"]+)"', s)
    if m:
        cat_label, cat_slug = m.group(1), m.group(2)
    agent = ''
    am = re.search(r'<a[^>]+href="/agents/([^"]+)"', s)
    if am:
        agent = am.group(1)
    sm = re.search(r'Source:\s*([A-Za-z]+)\s*·', txt(s))
    source_name = sm.group(1) if sm else ''
    if not source_name and citation:
        host = urllib.parse.urlparse(citation).netloc.lower()
        if 'ycombinator' in host:
            source_name = 'HN'
        elif 'reddit' in host:
            source_name = 'Reddit'
        elif host.endswith('x.com') or 'twitter' in host:
            source_name = 'X'
        else:
            source_name = '部落格'
    cat = cat_slug if cat_slug in KNOWN_CATEGORIES else 'other'
    if not cat or cat == 'other':
        low = (cat_label or '').lower()
        for k in KNOWN_CATEGORIES:
            if k in low or (k == 'software' and 'dev' in low):
                cat = k
                break
    if agent not in KNOWN_AGENTS:
        agent = 'other'
    def section(label):
        m = re.search(label + r'</dt><dd[^>]*>(.*?)</dd>', s, re.S)
        return txt(m.group(1)) if m else ''
    what = section('What they did')
    how = section('How it went')
    worth = section('Worth knowing')
    pm = re.search(r'<p class="mt-3 font-mono[^"]*"[^>]*>(.*?)</p>', s, re.S)
    prompt_en = txt(pm.group(1)) if pm else ''
    return {
        'slug': slug, 'title': title, 'summary': summary, 'what': what, 'how': how, 'worth': worth,
        'prompt': '', 'promptEn': prompt_en, 'date': date,
        'category': cat, 'agent': agent, 'sourceName': source_name, 'sourceUrl': citation,
    }


def main():
    os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
    apath = os.path.join(ROOT, 'data', 'articles.json')
    articles = []
    if os.path.exists(apath):
        with open(apath, 'r', encoding='utf-8') as f:
            articles = json.load(f)
    have = {a['slug'] for a in articles}

    try:
        xml = fetch(FEED_URL)
    except Exception as e:
        print(f'feed fetch failed: {e}', file=sys.stderr)
        sys.exit(1)
    feed_items = parse_feed(xml)
    new_items = [it for it in feed_items if it['slug'] not in have][:12]
    print(f'feed items: {len(feed_items)}, new: {len(new_items)}')

    added = []
    for it in new_items:
        try:
            c = parse_case(it['slug'])
            title_en = c['title'] or it['title']
            summary_en = c['summary'] or it['description']
            title_zh = translate(title_en)
            summary_zh = translate(summary_en)
            rec = {
                'slug': c['slug'],
                'title': title_zh or title_en,
                'summary': summary_zh or summary_en,
                'what': translate(c['what']),
                'how': translate(c['how']),
                'worth': translate(c['worth']),
                'prompt': translate(c['promptEn']),
                'promptEn': c['promptEn'],
                'category': c['category'],
                'agent': c['agent'],
                'date': c['date'] or datetime.now(TAIPEI).strftime('%Y-%m-%d'),
                'sourceName': c['sourceName'],
                'sourceUrl': c['sourceUrl'],
                'featured': '1',
            }
            articles.append(rec)
            added.append(rec)
            print(f"added: {rec['slug']} | {rec['category']} | {rec['agent']}")
        except Exception as e:
            print(f"parse failed {it['slug']}: {e}", file=sys.stderr)
        time.sleep(0.4)

    if added:
        with open(apath, 'w', encoding='utf-8') as f:
            json.dump(articles, f, ensure_ascii=False, indent=1)
        now_tw = datetime.now(TAIPEI)
        issue = now_tw.strftime('%Y-%m-%d')
        slugs = [a['slug'] for a in added][:6]
        cats = []
        for a in added:
            lbl = CAT_LABELS.get(a['category'], '其他')
            if lbl not in cats:
                cats.append(lbl)
        digest = {
            'issueDate': issue,
            'title': f'每日精選：{now_tw.month} 月 {now_tw.day} 日最新 {len(added)} 則 AI 實戰',
            'intro': '今天的每日精選整理自最新公開的 AI Agent 案例，涵蓋' + '、'.join(cats) + '。每一則都附原文連結；免費訂閱電子報，就能在網頁內閱讀完整做法、注意事項與可複製的 Prompt。',
            'slugs': slugs,
            'updatedAt': int(time.time() * 1000),
        }
        dpath = os.path.join(ROOT, 'data', 'digest.json')
        lpath = os.path.join(ROOT, 'data', 'digests.json')
        digests = []
        if os.path.exists(lpath):
            try:
                with open(lpath, 'r', encoding='utf-8') as f:
                    digests = json.load(f)
            except Exception:
                digests = []
        digests = [d for d in digests if d.get('issueDate') != issue]
        digests.insert(0, {'issueDate': digest['issueDate'], 'title': digest['title'], 'intro': digest['intro'], 'slugs': digest['slugs']})
        digests = digests[:30]
        with open(dpath, 'w', encoding='utf-8') as f:
            json.dump(digest, f, ensure_ascii=False, indent=1)
        with open(lpath, 'w', encoding='utf-8') as f:
            json.dump(digests, f, ensure_ascii=False, indent=1)
        print(f'wrote digest {issue} with {len(slugs)} slugs')
    else:
        print('no new cases today')


if __name__ == '__main__':
    main()
