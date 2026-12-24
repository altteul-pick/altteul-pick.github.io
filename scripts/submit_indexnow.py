#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
알뜰픽(altteul-pick.github.io) IndexNow 제출 스크립트
  · 루트의 32자 hex 키 파일({key}.txt)을 읽어 keyLocation과 함께
    sitemap.xml의 index 가능 URL(noindex 페이지 제외)을 https://api.indexnow.org/IndexNow 에 POST한다.
  · 응답 HTTP 200(정상) 또는 202(접수) 이면 성공.
  · 재실행: python3 scripts/submit_indexnow.py
    (배포 후 루트 키 파일이 https://altteul-pick.github.io/{key}.txt 로 200 응답하는 상태에서 실행해야 한다)
"""
import json, pathlib, re, sys, urllib.request

BASE = 'https://altteul-pick.github.io/'
ROOT = pathlib.Path(__file__).resolve().parent.parent
ENDPOINT = 'https://api.indexnow.org/IndexNow'


def find_key():
    keys = [p for p in ROOT.glob('*.txt') if re.fullmatch(r'[0-9a-f]{32}', p.stem) and p.read_bytes().strip().decode('utf-8', 'ignore') == p.stem]
    if not keys:
        raise SystemExit('IndexNow 키 파일({32자 hex}.txt)이 루트에 없습니다')
    return keys[0].stem


def indexable_urls():
    xml = (ROOT / 'sitemap.xml').read_text(encoding='utf-8')
    locs = re.findall(r'<loc>(.*?)</loc>', xml)
    out = []
    for loc in locs:
        rel = loc[len(BASE):] if loc.startswith(BASE) else None
        if rel is None:
            continue
        fp = ROOT / rel / 'index.html' if rel.endswith('/') or rel == '' else ROOT / rel
        if fp.exists() and 'noindex' in fp.read_text(encoding='utf-8')[:4000]:
            continue  # /combine/kt/ 등 noindex 페이지는 제출하지 않는다
        out.append(loc)
    return out


def main():
    key = find_key()
    urls = indexable_urls()
    payload = {
        'host': 'altteul-pick.github.io',
        'key': key,
        'keyLocation': f'{BASE}{key}.txt',
        'urlList': urls,
    }
    req = urllib.request.Request(
        ENDPOINT, data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json; charset=utf-8'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            code = r.status
            body = r.read().decode('utf-8', 'ignore')[:200]
    except urllib.error.HTTPError as e:
        code = e.code
        body = e.read().decode('utf-8', 'ignore')[:200]
    print(f'IndexNow POST -> HTTP {code} · urls={len(urls)} · key={key}')
    if body.strip():
        print('body:', body.strip())
    if code not in (200, 202):
        sys.exit(1)


if __name__ == '__main__':
    main()
