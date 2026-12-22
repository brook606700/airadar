#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""從多個對標來源抓取最新公開資訊，寫入 data/news.json。
來源：TheAI 學院、AI郵報、Prompts AI 指令庫 的 RSS。
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = 'Mozilla/5.0 (compatible; AIRadarBot/1.0; +https://brook606700.github.io/airadar/)'
TAIPEI = timezone(timedelta(hours=8))
SOURCES = [
    ('TheAI 學院', 'https://www.theai.tw/rss.xml'),
    ('AI郵報', 'https://www.aiposthub.com/rss/'),
    ('Prompts AI 指令庫', 'https://prompts.tw/rss.xml'),
]


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/rss+xml, application/xml, text/xml, */*'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', errors='replace')


def clean(s):
    s = re.sub(r'<!\[CDATA\[(.*?)\]\]>', r'\1', s or '', flags=re.S)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = unescape(s)
    return re.sub(r'\s+', ' ', s).strip()


def parse_rss(xml, source):
    out = []
    for block in re.findall(r'<item>(.*?)</item>', xml, re.S):
        def tag(name):
            m = re.search(r'<' + name + r'[^>]*>(.*?)</' + name + r'>', block, re.S)
            return clean(m.group(1)) if m else ''
        link = tag('link')
        title = tag('title')
        desc = tag('description')
        pub = tag('pubDate')
        if not link or not title:
            continue
        try:
            dt = parsedate_to_datetime(pub).astimezone(TAIPEI)
            date = dt.strftime('%Y-%m-%d')
            ts = int(dt.timestamp() * 1000)
        except Exception:
            date = ''
            ts = 0
        out.append({
            'title': title,
            'link': link,
            'summary': desc[:320],
            'date': date,
            'ts': ts,
            'source': source,
        })
    return out


def main():
    path = os.path.join(ROOT, 'data', 'news.json')
    old = []
    if os.path.exists(path):
        try:
            old = json.load(open(path, encoding='utf-8')).get('items', [])
        except Exception:
            old = []
    by_link = {x.get('link'): x for x in old if x.get('link')}
    fetched = 0
    errors = []
    for source, url in SOURCES:
        try:
            items = parse_rss(fetch(url), source)
            fetched += len(items)
            for it in items:
                by_link[it['link']] = it
        except Exception as e:
            errors.append(f'{source}: {e}')
            print(f'fetch failed {source}: {e}', file=sys.stderr)
    items = sorted(by_link.values(), key=lambda x: (x.get('date', ''), x.get('ts', 0)), reverse=True)
    items = items[:60]
    payload = {
        'updatedAt': int(datetime.now(TAIPEI).timestamp() * 1000),
        'sources': [s for s, _ in SOURCES],
        'items': items,
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print(f'news updated: fetched={fetched}, total={len(items)}, errors={len(errors)}')


if __name__ == '__main__':
    main()
