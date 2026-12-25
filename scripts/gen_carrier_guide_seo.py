#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
알뜰픽(altteul-pick.github.io) 통신사 45곳 개별 SEO 페이지 · 검색 유입용 가이드 5종 재생성 (2026-12-25)
  · index.html의 const DATA(현행 5,109건·45개사)를 읽어
    1) /carriers/{slug}/index.html — 통신사 45개사 개별 페이지
    2) /carriers/index.html — 45개사 허브(각 개별 페이지로 내부 링크)
    3) /guide/, /guide/best-2026-12/, /guide/lifetime-vs-promo/,
       /guide/internet-bundle/, /guide/self-activation/ — 비교·가이드 5종
    4) sitemap.xml에 신규 URL 전수 반영(기존 URL 100% 보존)
  · 각 페이지: title/description/canonical/OG/twitter, @graph JSON-LD,
    GA4 2종(G-CRRJ5RSWRH · G-7VG4YD7SJX) + Abacus 카운터(?notrack·?noview=1·봇 제외),
    모바일 390px 대응(landing.css), /carriers/·/guide/·/combine/·홈 상호 내부 링크.
  · 재실행: python3 scripts/gen_carrier_guide_seo.py
    (또는 매일 04:30 자동 갱신 스크립트인 scripts/gen_combine_seo.py가 끝에서 자동 호출)
"""
import sys, json, re, html, pathlib, importlib.util
import xml.etree.ElementTree as ET
from collections import Counter

SCRIPTS = pathlib.Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
BASE = 'https://altteul-pick.github.io/'

# 공용 생성기(gen_combine_seo.py)의 DATA·CSS·카드·셸을 그대로 재사용한다
_spec = importlib.util.spec_from_file_location('gen_combine_seo', str(SCRIPTS / 'gen_combine_seo.py'))
g = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g)

g.build_grids()
COMB = g.classify_plans()
g.COMB = COMB
# relgrid_html()가 쓰는 결합 카운트 라벨을 gen_combine_seo.main()과 동일하게 채워 둔다
_nU = len(COMB['uplus']['strict']); _nS = len(COMB['skb']['strict']); _nK = len(COMB['kt']['strict'])
g.COMBINE_SUBS['combine'] = f'LG U+ {_nU:,} · SKB {_nS:,} · KT 확인 중'
g.COMBINE_SUBS['combine/uplus'] = f'{_nU:,}개 · 공식 확인'
g.COMBINE_SUBS['combine/skb'] = f'{_nS:,}개 · 공식 확인'
g.COMBINE_SUBS['combine/kt'] = '요금제 단위 확인 중'

LASTMOD = g.LASTMOD
DATADATE = g.DATADATE
COMB_DATE = getattr(g, 'COMB_DATE', '2026-12-24')
ROWS = g.ROWS
CARRIERS = g.CARRIERS
NET_NAMES = g.NET_NAMES
NET_CLS = g.NET_CLS
BROADBAND = {
    'skb': 'SK브로드밴드(알뜰한 결합)',
    'kt': 'KT(인터넷–MVNO 이동전화 결합)',
    'uplus': 'LG U+(참 쉬운 가족 결합)',
}

# ---------------- 통신사 슬러그 매핑(45개사, 영문 직관·충돌 없음) ----------------
SLUGS = {
    '큰사람': 'keunsaram',
    'KG모바일': 'kgmobile',
    '프리티': 'freet',
    'KT엠모바일': 'ktmmobile',
    '쉐이크모바일': 'shakemobile',
    'A모바일': 'amobile',
    '고고모바일': 'gogomobile',
    '에이모바일': 'emobile',
    '티플러스': 'tplus',
    'GME모바일': 'gmemobile',
    '모나': 'mona',
    '모빙': 'mobing',
    '슈가모바일': 'sugamobile',
    '아이즈모바일': 'eyesmobile',
    '이지모바일': 'egmobile',
    '스마텔': 'smartel',
    '이야기모바일': 'eyagi',
    '찬스모바일': 'chansmobile',
    '핀다이렉트': 'findirect',
    '시월모바일': 'siwolmobile',
    '조이텔': 'joytel',
    '토스모바일': 'tossmobile',
    '인스모바일': 'insmobile',
    '더원모바일': 'theonemobile',
    'WELL': 'well',
    '위너스텔': 'winnerstel',
    '마블링': 'marbling',
    '아시아모바일': 'asiamobile',
    '알비레오모바일': 'albireomobile',
    '유니컴즈': 'unicomz',
    '에스원안심모바일': 's1ansimmobile',
    '에르엘': 'erel',
    'LG헬로모바일': 'hellomobile',
    'SK세븐모바일': 'sk7mobile',
    'KB리브모바일': 'kblivemobile',
    'KCTV': 'kctv',
    'KT스카이라이프': 'ktskylife',
    'U+유모바일': 'umobile',
    '비즈인모바일': 'bizinmobile',
    '다날모바일': 'danalmobile',
    '코로': 'koro',
    'U+공식온라인스토어': 'uplusstore',
    'SKT air': 'sktair',
    'KT': 'kt',
    'LG U+': 'lgu',
}
assert len(SLUGS) == len(CARRIERS), (len(SLUGS), len(CARRIERS))
assert set(SLUGS) == set(CARRIERS), set(CARRIERS) ^ set(SLUGS)
assert len(set(SLUGS.values())) == len(SLUGS), 'duplicate slug'
SLUG_BY_IDX = [SLUGS[n] for n in CARRIERS]

esc = g.esc
won = g.won

# ---------------- 데이터 집계 ----------------
CAR_ROWS = {ci: sorted([r for r in ROWS if r[0] == ci], key=g.sortkey) for ci in range(len(CARRIERS))}
assert all(len(v) > 0 for v in CAR_ROWS.values()), [CARRIERS[k] for k, v in CAR_ROWS.items() if not v]

COMB_BY_CAR = {ci: Counter() for ci in range(len(CARRIERS))}
for key in g.ISP_KEYS:
    for rec in COMB[key]['strict']:
        COMB_BY_CAR[rec['r'][0]][key] += 1


def is_promo(r):
    """기간할인: 할인 기간(개월)이 있고 할인 종료 후 정가가 현재 월 요금보다 비쌈"""
    pm, p, reg = r[11], r[10], r[12]
    return pm is not None and pm > 0 and reg > p


LIFE_ROWS = sorted([r for r in ROWS if g.is_life(r)], key=g.sortkey)
PROMO_ROWS = sorted([r for r in ROWS if is_promo(r)], key=g.sortkey)
ESIM_ROWS = [r for r in ROWS if 'esim' in str(r[3]).lower()]
USIMFREE_ROWS = g.SUBS['usim-free'][0]


def pct(part, whole):
    return round(part * 100 / whole) if whole else 0


# ---------------- 공용 HTML 조각 ----------------
def faq_html(qa):
    return ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in qa)


def xnav_guide(cur_gslug, prefix):
    out = []
    for gslug, gnav, gdot, gsub in g.GUIDE_NAV:
        cur = ' aria-current="page"' if gslug == cur_gslug else ''
        out.append(f'<a href="{prefix}{gslug}/"{cur}>{esc(gnav)}</a>')
    out.append(f'<a href="{prefix}carriers/">통신사 45곳</a>')
    out.append(f'<a href="{prefix}combine/">인터넷 결합</a>')
    return '<nav class="xnav" aria-label="알뜰픽 가이드 이동">' + ''.join(out) + '</nav>'


def xnav_carrier(slug, prefix):
    out = [
        f'<a href="{prefix}carriers/">통신사 45곳</a>',
        f'<a href="{prefix}lifetime/">평생요금제</a>',
        f'<a href="{prefix}10gb/">10GB 이상</a>',
        f'<a href="{prefix}15gb/">15GB 이상</a>',
        f'<a href="{prefix}100gb/">100GB 이상</a>',
        f'<a href="{prefix}combine/">인터넷 결합</a>',
        f'<a href="{prefix}guide/">가이드</a>',
    ]
    return '<nav class="xnav" aria-label="알뜰픽 관련 페이지 이동">' + ''.join(out) + '</nav>'


def related_nav(cur_slug, prefix):
    return ('<nav class="related" aria-label="알뜰폰 검색어별 최저가·가이드">\n'
            '    <h2 class="sec-h2">알뜰폰 검색어별 최저가 · 가이드</h2>\n'
            f'    {g.relgrid_html(cur_slug, prefix)}\n'
            '  </nav>\n')


def footer(prefix):
    return g.FOOTER_HTML.format(datadate=DATADATE, lastmod=LASTMOD, combdate=COMB_DATE, footer_links=g.footer_links(prefix))


def plan_link_or_text(r, cap=46):
    nm = str(r[3])
    disp = nm if len(nm) <= cap else nm[:cap - 1].rstrip() + '…'
    return f'<a href="{esc(g.primary_link(r))}" target="_blank" rel="noopener noreferrer" data-ap-clk="apply">{esc(disp)}</a>'


def carrier_itemlist(anchor, rows, list_id='top10', title='최저가 TOP'):
    return {
        '@type': 'ItemList', '@id': f'{anchor}#{list_id}',
        'name': f'{title} (현재 월 요금 낮은 순)',
        'numberOfItems': len(rows),
        'itemListOrder': 'https://schema.org/ItemListOrderAscending',
        'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'name': str(r[3]),
             'url': g.primary_link(r),
             'description': f'{NET_NAMES[r[1]]} · {r[4]} · 통화 {r[7]} · 월 {won(r[10])}원'}
            for i, r in enumerate(rows)
        ],
    }


def guide_jsonld(anchor, title, desc, crumbs, qa, kind='Article', extra=None, date=None):
    node = {
        '@type': kind, '@id': f'{anchor}#webpage', 'url': anchor, 'name': title,
        'headline': title, 'description': desc, 'inLanguage': 'ko-KR',
        'datePublished': date or LASTMOD, 'dateModified': date or LASTMOD,
        'author': {'@type': 'Organization', 'name': '알뜰픽', 'url': BASE},
        'publisher': {'@type': 'Organization', 'name': '알뜰픽 (알픽)', 'url': BASE},
        'mainEntityOfPage': {'@type': 'WebPage', '@id': anchor},
        'isPartOf': {'@type': 'WebSite', 'name': '알뜰픽 (알픽)', 'url': BASE},
        'primaryImageOfPage': {'@type': 'ImageObject', 'url': f'{BASE}og.png', 'width': 1200, 'height': 630},
        'breadcrumb': {'@id': f'{anchor}#breadcrumb'},
    }
    graph = [
        node,
        {'@type': 'BreadcrumbList', '@id': f'{anchor}#breadcrumb', 'itemListElement': crumbs},
        {'@type': 'FAQPage', '@id': f'{anchor}#faq', 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in qa
        ]},
    ]
    if extra:
        graph.append(extra)
    return json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False).replace('</', '<\\/')


def page(anchor, prefix, title, desc, keywords, robots, ld, body):
    return g.html_shell(title, desc, keywords, anchor, robots, ld, prefix, body)


# =====================================================================
# 작업 1: 통신사별 개별 SEO 페이지 (/carriers/{slug}/)
# =====================================================================
def build_carrier_page(ci):
    name = CARRIERS[ci]
    slug = SLUG_BY_IDX[ci]
    rows = CAR_ROWS[ci]
    n = len(rows)
    minp = rows[0][10]
    top = rows[:10]
    nets = Counter(r[1] for r in rows)
    techs = Counter(r[2] for r in rows)
    lifes = [r for r in rows if g.is_life(r)]
    promos = [r for r in rows if is_promo(r)]
    esims = [r for r in rows if 'esim' in str(r[3]).lower()]
    usimfree = [r for r in rows if bool(r[23] & 8) or r[19] == 0]
    comb = COMB_BY_CAR[ci]
    nc = sum(comb.values())
    main_net = nets.most_common(1)[0][0]
    dot = NET_CLS[main_net]

    nets_short = ' · '.join(f'{NET_NAMES[k]} {nets[k]:,}개' for k in (0, 1, 2) if nets[k])
    nets_txt = ', '.join(f'{NET_NAMES[k]} {nets[k]:,}개' for k in (0, 1, 2))
    tech_txt = ', '.join(f'{g.TECH[k]} {techs[k]:,}개' for k in (0, 1) if techs[k])

    anchor = f'{BASE}carriers/{slug}/'
    title = f'{name} 알뜰폰 요금제 추천·최저가 비교 ({n:,}개) | 알뜰픽'
    desc = (f'{name} 알뜰폰 요금제 {n:,}개 최저가 비교. 최저 월 {won(minp)}원, {nets_short}. '
            f'평생할인 {len(lifes):,}개 · 인터넷 결합 확인 {nc:,}개. 데이터·통화·12개월 총액까지 {DATADATE} 기준.')
    if len(desc) > 155:
        desc = (f'{name} 알뜰폰 요금제 {n:,}개 최저가 비교. 최저 월 {won(minp)}원, '
                f'평생할인 {len(lifes):,}개 · 인터넷 결합 확인 {nc:,}개. {DATADATE} 기준.')
    keywords = (f'{name}, {name} 알뜰폰, {name} 요금제, {name} 알뜰폰 요금제 추천, {name} 최저가, '
                f'{name} 유심, {name} eSIM, 알뜰폰 최저가, 알뜰요금제, 알뜰픽')

    best = rows[0]
    best_disc = g.disc(best)[1]
    lead = (f'{name}의 알뜰폰 요금제 {n:,}개를 현재 월 요금이 싼 순서로 정리했습니다. '
            f'통신망은 {nets_short}이며, 가장 싼 요금제는 {best[3]}({best[4]}) 월 {won(minp)}원입니다.')

    # FAQ (실제 DATA 기반 4개)
    qa = []
    qa.append((f'{name} 알뜰폰 요금제 중 가장 싼 요금제는?',
               f'{best[3]} ({best[4]} · 통화 {best[7]}) 월 {won(minp)}원입니다. {best_disc}, '
               f'12개월 총액 {won(g.total_for(best, 12))}원 ({DATADATE} 기준). '
               f'같은 가격이면 데이터가 많은 순서로 정리했으며, 가입 전 {name} 공식 채널에서 최종 조건을 확인하세요.'))
    qa.append((f'{name}은 어느 통신망을 쓰나요?',
               f'알뜰픽이 수집한 {name} 요금제 {n:,}개 중 {nets_txt}이고, 통신 기술은 {tech_txt}입니다. '
               f'eSIM 표기 요금제는 {len(esims):,}개, 유심 무료 혜택 표기 요금제는 {len(usimfree):,}개입니다 ({DATADATE} 기준).'))
    if lifes:
        lb = lifes[0]
        qa.append((f'{name} 평생요금제가 있나요?',
                   f'네, {name} 요금제 중 평생할인 요금제가 {len(lifes):,}개 있습니다. 가장 싼 평생할인 요금제는 '
                   f'{lb[3]}({lb[4]}) 월 {won(lb[10])}원입니다. 평생할인은 할인 기간 없이 같은 월 요금이 유지되는 표기 기준입니다.'))
    else:
        qa.append((f'{name} 평생요금제가 있나요?',
                   f'현재 수집된 {name} 요금제 {n:,}개 중 평생할인 표기 요금제는 없습니다. '
                   f'기간할인 요금제는 할인 종료 후 정가로 오르므로 12개월 총액을 함께 확인하세요 ({DATADATE} 기준).'))
    partners = [k for k in g.ISP_KEYS if name in g.ISP_BRANDS[k]]
    if nc:
        hits = ', '.join(f'{g.COMBINE_INFO[k]["name"]} {comb[k]}개' for k in g.ISP_KEYS if comb[k])
        comb_ans = (f'{name} 요금제 중 요금제 단위로 인터넷 결합이 공식 확인된 요금제는 {nc:,}개입니다({hits}). '
                    f'인터넷 요금 할인 금액과 최소 데이터 스펙 등 자세한 결합 조건은 알뜰픽 인터넷 결합 페이지에서 확인하세요.')
    elif partners:
        pn = ', '.join(BROADBAND[k] for k in partners)
        comb_ans = (f'현재 수집 데이터에서 {name} 요금제 중 요금제 단위로 공식 확인된 인터넷 결합 요금제는 없습니다. '
                    f'다만 {name}은(는) {pn} 공식 제휴사 목록에 있어 사업자·요금제별 협의에 따라 결합이 가능할 수 있습니다. '
                    f'가입 전 {name} 고객센터와 인터넷 통신사에서 확인하세요.')
    else:
        comb_ans = (f'현재 수집 데이터에서 {name} 요금제 중 요금제 단위로 공식 확인된 인터넷 결합 요금제는 없고, '
                    f'SK브로드밴드·KT·LG U+ 공식 제휴사 목록에도 없습니다. '
                    f'결합 여부는 요금제별로 달라질 수 있으니 가입 전 {name} 고객센터에서 확인하세요 ({COMB_DATE} 확인 기준).')
    qa.append((f'{name} 요금제로 인터넷 결합이 되나요?', comb_ans))

    # 대표 데이터 구간 최저가
    brackets = [
        ('10GB 이상', lambda r: r[5] >= 10),
        ('15GB 이상', lambda r: r[5] >= 15),
        ('100GB 이상', lambda r: r[5] >= 100),
        ('평생할인', g.is_life),
    ]
    trows = []
    for label, fn in brackets:
        cand = next((r for r in rows if fn(r)), None)
        if not cand:
            continue
        trows.append(
            '<tr>'
            f'<th>{esc(label)}</th>'
            f'<td>{plan_link_or_text(cand)}</td>'
            f'<td>월 {won(cand[10])}원</td>'
            f'<td>{esc(cand[4])} · {esc(cand[7])}</td>'
            f'<td>{won(g.total_for(cand, 12))}원</td>'
            '</tr>')
    bracket_table = ''
    if trows:
        bracket_table = (
            '<section id="bracket-best"><h2 class="sec-h2">' + esc(name) + ' 대표 데이터 구간 최저가</h2>'
            '<p class="note">' + esc(name) + ' 요금제 중 10GB·15GB·100GB 이상과 평생할인 구간에서 현재 월 요금이 가장 낮은 요금제입니다. '
            '같은 가격이면 데이터가 많은 순서이고, ‘12개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함합니다.</p>'
            '<div class="tablewrap"><table class="dtable"><thead><tr><th>구간</th><th>최저 요금제</th><th>현재 월 요금</th><th>데이터 · 통화</th><th>12개월 총액</th></tr></thead>'
            '<tbody>' + ''.join(trows) + '</tbody></table></div></section>')

    cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(top))
    topn = len(top)
    tiles = f"""  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">{esc(name)} 요금제</div><div class="tv">{n:,}개</div><div class="ts">최저 {won(minp)}원~</div></div>
      <div class="tile"><div class="tl">망 구성</div><div class="tv">{esc(NET_NAMES[main_net])}{'' if len(nets) == 1 else ' 중심'}</div><div class="ts">{esc(nets_short)}</div></div>
      <div class="tile"><div class="tl">평생요금제</div><div class="tv">{len(lifes):,}개</div><div class="ts">{'최저 ' + won(lifes[0][10]) + '원~' if lifes else '평생할인 표기 없음'}</div></div>
      <div class="tile"><div class="tl">인터넷 결합 확인</div><div class="tv">{nc:,}개</div><div class="ts">요금제 단위 확인 · {COMB_DATE}</div></div>
    </div>
  </section>"""

    intro = (
        f'<p><b>{esc(name)}</b>의 알뜰폰 요금제 <b>{n:,}개</b>를 현재 월 요금이 낮은 순서로 정리했습니다. '
        f'통신망은 {esc(nets_txt)}이며, 최저 월 요금은 <b>{won(minp)}원</b>({esc(best[3])})입니다. '
        f'평생할인 요금제는 {len(lifes):,}개, 기간할인 요금제는 {len(promos):,}개이고, '
        f'요금제 단위로 인터넷 결합이 공식 확인된 요금제는 {nc:,}개입니다.</p>'
        '<p>표의 <b>현재 월 요금</b>은 통신사가 표시한 할인가(페이백 미반영)이고, <b>12개월 총액</b>은 할인 기간은 현재 월 요금, '
        '할인 종료 후는 정가로 합산해 확인된 유심비(1회)를 더한 값입니다. 조건을 더 좁혀 보려면 '
        f'<a href="../../">알뜰픽 메인 앱</a>에서 망·데이터·QoS·가격 조건으로 비교하세요.</p>')

    warn = (
        f'<div class="box warn"><h3>가입 전 꼭 확인하세요</h3>'
        f'<p>기간할인 요금제 {len(promos):,}개는 할인 기간이 끝나면 정가로 오릅니다. ‘12개월 총액’은 할인 기간은 현재 월 요금, '
        f'할인 종료 후 정가, 확인된 유심비(1회)를 포함한 값입니다. '
        f'유심 무료 혜택 표기 {len(usimfree):,}개 · eSIM 표기 {len(esims):,}개.</p>'
        f'<p class="small">가격·혜택·결합 조건은 수시로 바뀌므로 가입 전 {esc(name)} 공식 채널에서 최종 조건을 확인하세요. '
        f'알뜰픽은 통신사·플랫폼과 제휴 관계가 없습니다. 데이터 기준일 {DATADATE}.</p></div>')

    crumbs_ld = [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': f'통신사 {len(CARRIERS)}곳 최저가', 'item': f'{BASE}carriers/'},
        {'@type': 'ListItem', 'position': 3, 'name': name, 'item': anchor},
    ]
    ld = g.jsonld_page(anchor, title, desc, crumbs_ld,
                       carrier_itemlist(anchor, top, 'top10', f'{name} 알뜰폰 요금제 최저가 TOP {topn}'), qa)

    body = f"""<header class="hd">
  <div class="hd-in">
    <a class="logo" href="../../">알뜰픽</a>
    <span class="hd-meta">{esc(name)} · {n:,}개</span>
  </div>
</header>

<main class="wrap">
  <nav class="crumb" aria-label="위치"><a href="../../">알뜰픽</a><span class="sep" aria-hidden="true">›</span><a href="../">통신사 {len(CARRIERS)}곳</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">{esc(name)}</span></nav>
  <div class="phead">
    <span class="kicker">{esc(name)} · 알뜰폰 요금제 최저가</span>
    <h1>{esc(name)} 알뜰폰 요금제 추천·최저가 비교</h1>
    <p class="lead">{esc(lead)}</p>
    <p class="hmeta">{n:,}개 · {won(minp)}원~ · {esc(nets_short)} · {DATADATE} 기준</p>
    <a class="maincta" href="../../">알뜰픽 메인 앱에서 {esc(name)} 요금제 비교하기 →</a>
    {xnav_carrier(slug, '../../')}
  </div>

{tiles}

  <section class="intro" aria-label="요약 설명">
    {intro}
  </section>

  {bracket_table}

  <section id="ranking"><h2 class="sec-h2">{esc(name)} 알뜰폰 요금제 최저가 TOP {topn}</h2>
    <p class="note">{esc(name)} 요금제 {n:,}개 중 현재 월 요금이 낮은 순서로 {topn}개입니다. 같은 가격이면 데이터가 많은 순서이고, ‘12개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함합니다.</p>
    <div class="plist" role="list" aria-label="{esc(name)} 알뜰폰 요금제 최저가순">{cards}</div></section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">{esc(name)} 자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer" aria-label="주의사항">{warn}</section>

  {g.xcta_block('../../')}

  {related_nav('carriers/' + slug, '../../')}

{footer('../../')}
</main>"""
    return page(anchor, '../../', title, desc, keywords, 'index, follow', ld, body)


# ---------------- /carriers/ 허브(45개사 개별 페이지 내부 링크) ----------------
def build_carriers_hub():
    cfg = g.PAGE_BY_SLUG['carriers']
    base_html = g.build_landing_page(cfg)

    # 카드 안 통신사 이름 → 개별 페이지 링크
    for ci, name in enumerate(CARRIERS):
        old = f'<span class="car">{esc(name)}</span> · '
        new = f'<a class="car" href="{SLUG_BY_IDX[ci]}/">{esc(name)}</a> · '
        assert old in base_html, name
        base_html = base_html.replace(old, new)

    # 45개사 디렉터리 섹션
    cidx = sorted(range(len(CARRIERS)), key=lambda c: (-len(CAR_ROWS[c]), CARRIERS[c]))
    items = []
    for ci in cidx:
        rows = CAR_ROWS[ci]
        dot = NET_CLS[rows[0][1]]
        items.append(
            f'<a href="{SLUG_BY_IDX[ci]}/"><b><span class="dot {dot}"></span>{esc(CARRIERS[ci])}</b>'
            f'<span>{len(rows):,}개 · 최저 {won(rows[0][10])}원~</span></a>')
    section = (
        f'<section id="carrier-index"><h2 class="sec-h2">알뜰폰 통신사 {len(CARRIERS)}곳 개별 페이지</h2>'
        f'<p class="note">통신사 이름을 누르면 해당 통신사의 전체 요금제 수·최저가·망 구성·평생요금제·인터넷 결합 확인 수와 FAQ를 볼 수 있습니다. 요금제가 많은 순서입니다.</p>'
        '<div class="relgrid" role="list" aria-label="알뜰폰 통신사 45곳 개별 페이지">' + ''.join(items) + '</div></section>\n\n  ')
    marker = '<section id="carrier-best">'
    assert marker in base_html
    base_html = base_html.replace(marker, section + marker, 1)
    return base_html


# =====================================================================
# 작업 2: 검색 유입용 비교·가이드 SEO 페이지 (/guide/ 5종)
# =====================================================================
def guide_shell(gslug, title, desc, keywords, ld, body):
    anchor = f'{BASE}{gslug}/'
    prefix = '../../' if gslug != 'guide' else '../'
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


def guide_header(gslug, crumb_html, kicker, h1, lead, hmeta, cta_html, prefix):
    return f"""<header class="hd">
  <div class="hd-in">
    <a class="logo" href="{prefix}">알뜰픽</a>
    <span class="hd-meta">알뜰폰 가이드</span>
  </div>
</header>

<main class="wrap">
  <nav class="crumb" aria-label="위치"><a href="{prefix}">알뜰픽</a><span class="sep" aria-hidden="true">›</span>{crumb_html}</nav>
  <div class="phead">
    <span class="kicker">{kicker}</span>
    <h1>{h1}</h1>
    <p class="lead">{lead}</p>
    <p class="hmeta">{hmeta}</p>
    {cta_html}
    {xnav_guide(gslug, prefix)}
  </div>
"""


def guide_footer(gslug, prefix, extra_sections=''):
    return f"""
{extra_sections}
  {g.xcta_block(prefix, gslug)}
  {related_nav(gslug, prefix)}

{footer(prefix)}
</main>"""


# ---------- 가이드 1: /guide/ 허브 ----------
def build_guide_hub():
    gslug = 'guide'
    anchor = f'{BASE}guide/'
    prefix = '../'
    n_life = len(LIFE_ROWS)
    n_free = len(g.SUBS['free'][0])
    min_all = min(r[10] for r in ROWS)
    title = '알뜰폰 가이드 — 요금제 선택·무제한·1만원 이하·10GB·100GB·5G·자급제폰 조합·인터넷 결합 총정리 | 알뜰픽'
    desc = (f'알뜰폰 요금제 {len(ROWS):,}개·{len(CARRIERS)}개사를 {DATADATE} 기준으로 정리한 가이드. '
            f'2026년 12월 최저가 총정리, 평생요금제 vs 기간할인, 무제한(QoS) 속도별, 1만 원 이하, 1만~2만원대, 10GB~15GB, 100GB 이상, 5G, 통화 무제한 저용량, 자급제폰+알뜰폰 조합, eSIM·듀얼심, 효도폰, 인터넷 결합, 셀프개통 체크리스트.')
    keywords = '알뜰폰 가이드, 알뜰폰 요금제 추천, 알뜰폰 최저가, 알뜰폰 평생요금제, 알뜰폰 무제한, 1만원 이하 알뜰폰, 2만원대 알뜰폰, 알뜰폰 10GB, 알뜰폰 15GB, 알뜰폰 100GB, 5G 알뜰폰, 자급제폰 알뜰폰, eSIM 알뜰폰, 효도폰 요금제, 알뜰폰 인터넷 결합, 알뜰폰 셀프개통, 알뜰픽'
    qa = [
        ('알뜰폰 요금제를 고를 때 무엇을 먼저 봐야 하나요?',
         '데이터 사용량 구간(5GB·10GB·15GB·100GB 등)과 통화량을 정하고, 할인 기간이 끝난 뒤 정가와 12개월 총액을 비교하는 것이 먼저입니다. '
         '같은 조건이면 망(SKT망·KT망·LG U+망), 유심·eSIM 비용, 평생할인 여부를 확인하세요. 알뜰픽 메인 앱에서 조건별로 비교할 수 있습니다.'),
        ('알뜰픽에는 요금제가 몇 개나 정리되어 있나요?',
         f'{DATADATE} 기준 알뜰폰 통신사 {len(CARRIERS)}곳의 요금제 {len(ROWS):,}개를 공개 데이터에서 수집·중복 병합했습니다. '
         f'현재 월 최저 요금은 {won(min_all)}원, 평생할인 요금제는 {n_life:,}개입니다.'),
        ('평생요금제가 기간할인 요금제보다 항상 유리한가요?',
         '아닙니다. 평생요금제는 할인 종료 후 정가로 오르지 않는 대신 첫 달 요금이나 데이터·통화 조건이 다를 수 있습니다. '
         '기간할인 요금제도 12개월·24개월 총액으로 비교하면 더 저렴한 경우가 있으니 [평생요금제 vs 기간할인] 가이드에서 계산법을 확인하세요.'),
        ('인터넷 결합이나 셀프개통 방법도 알려주나요?',
         '네. 집 인터넷(SK브로드밴드·KT·LG U+)과 요금제 단위로 공식 확인된 결합 요금제와 할인 조건, 그리고 번호이동·eSIM·유심 셀프개통 준비물과 단계별 체크리스트를 가이드로 정리했습니다.'),
    ]
    guide_cards = [
        ('best-2026-12', '2026년 12월 알뜰폰 최저가 총정리',
         f'0원·초저가부터 5GB·10GB·15GB·71GB·100GB·180GB 이상, 평생요금제까지 구간별 최저가 요금제를 실제 데이터로 정리했습니다.'),
        ('lifetime-vs-promo', '알뜰폰 평생요금제 vs 기간할인 요금제 차이·계산법',
         f'평생요금제 {n_life:,}개와 기간할인 요금제 {len(PROMO_ROWS):,}개의 차이, 12·24·36개월 총액 계산법과 실제 가격 비교 예시.'),
        ('unlimited-plans', '알뜰폰 무제한 요금제 최저가 — 1·3·5·10Mbps QoS 속도별',
         f'무제한(QoS 포함) 요금제 {len([r for r in ROWS if r[6] >= 0 or r[5] >= 9999]):,}개를 1Mbps·3Mbps·5Mbps·10Mbps 속도별로 비교. 평생할인과 기간할인 분리, 12·24개월 총액.'),
        ('budget-under-10k', '월 1만 원 이하 알뜰폰 요금제 최저가',
         f'현재 월 1만 원 이하 요금제 {len([r for r in ROWS if r[10] <= 10000]):,}개를 가격대·데이터 구간별로 정리. 100GB 이상 대용량과 평생할인도 함께.'),
        ('phone-plus-mvno', '자급제폰 + 알뜰폰 조합 추천 — 24개월 총액 비교',
         f'자급제폰 21종 참고가와 실제 알뜰폰 요금제 4개 조합(1Mbps 평생·15GB·100GB·10Mbps)의 24개월 총액을 기종별로 비교.'),
        ('dual-sim', '알뜰폰 eSIM·듀얼심 요금제 비교',
         f'eSIM 표기 요금제 {len(ESIM_ROWS):,}개를 데이터 구간·통신사별로 비교. eSIM 무료 혜택과 듀얼심 구성·개통 체크리스트.'),
        ('senior-plans', '어르신·효도폰 알뜰폰 요금제 — 통화 무제한·소량 데이터',
         f'통화 무제한 요금제 중 데이터 1GB 이하 최저가와 데이터 없음(통화만)·3GB·5GB 구간별 최저가. 효도폰 체크리스트.'),
        ('data-10gb', '10GB~15GB 알뜰폰 요금제 최저가 — 직장인·보통 사용량',
         f'데이터 10~15GB 요금제 {len([r for r in ROWS if 10 <= r[5] <= 15]):,}개를 10·11·12·15GB 구간과 통화·QoS·평생할인별로 비교.'),
        ('data-100gb', '100GB 이상 대용량 알뜰폰 요금제 — 5Mbps·10Mbps QoS 비교',
         f'데이터 100GB 이상 요금제 {len([r for r in ROWS if r[5] >= 100]):,}개를 100~200GB 구간·5G/LTE·QoS 속도별로 비교. 영상·핫스팟용.'),
        ('5g-mvno', '5G 알뜰폰 요금제 최저가 총정리 — 망·데이터·QoS 비교',
         f'5G 알뜰폰 요금제 {len([r for r in ROWS if r[2] == 1]):,}개를 SKT·KT·LG U+ 망과 데이터 구간·QoS별로 비교.'),
        ('call-only', '통화 무제한 저용량 알뜰폰 — 서브폰·업무용 최저가',
         f'통화 무제한·데이터 3GB 이하 요금제 {len([r for r in ROWS if r[9] == 1 and 0 < r[5] <= 3 and not YOUTH_NAME_RE.search(str(r[3]))]):,}개를 500MB·1GB·2GB·3GB 구간별로 비교. 서브폰·업무용.'),
        ('under-20k', '월 1만~2만원대 알뜰폰 요금제 최저가 — 데이터 구간별',
         f'현재 월 10,001~20,000원 요금제 {len([r for r in ROWS if 10001 <= r[10] <= 20000]):,}개를 가격대·데이터 구간별로 정리.'),
        ('internet-bundle', 'SK·KT·LG 인터넷 결합 되는 알뜰폰 비교 가이드',
         f'LG U+ 요금제 단위 확인 {len(COMB["uplus"]["strict"]):,}개 · SKT·SKB {len(COMB["skb"]["strict"]):,}개 · KT 확인 중. 통신사별 할인 금액과 조건 비교.'),
        ('self-activation', '알뜰폰 번호이동·eSIM·유심 셀프개통 체크리스트',
         f'개통 전 확인사항, 기존 번호·결합 주의, 준비물과 단계별 체크리스트. eSIM 표기 요금제 {len(ESIM_ROWS):,}개·유심 무료 표기 {len(USIMFREE_ROWS):,}개.'),
    ]
    gcards = ''.join(
        f'<a class="gstep" href="{slug}/" style="text-decoration:none;color:inherit">'
        f'<h3><span class="sn">{i + 1}</span>{esc(t)}</h3><p>{esc(d)}</p>'
        f'<p class="small" style="color:var(--brand-dark);font-weight:700">가이드 보기 →</p></a>'
        for i, (slug, t, d) in enumerate(guide_cards))

    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': anchor},
    ], qa, kind='WebPage', extra={
        '@type': 'ItemList', '@id': f'{anchor}#guides', 'name': '알뜰픽 알뜰폰 가이드 목록', 'numberOfItems': len(guide_cards),
        'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': t, 'url': f'{BASE}guide/{slug}/'}
                            for i, (slug, t, d) in enumerate(guide_cards)],
    }, date=GEN_DATE)

    head = guide_header(
        gslug,
        '<span aria-current="page">알뜰폰 가이드</span>',
        '알뜰폰 가이드 · 비교 총정리',
        '알뜰폰 가이드 · 비교 총정리',
        '요금제 선택, 2026년 12월 최저가, 평생요금제와 기간할인의 차이, 무제한(QoS)·1만 원 이하·1만~2만원대·10GB~15GB·100GB 이상·5G·통화 무제한 저용량·자급제폰 조합·eSIM·효도폰, 인터넷 결합, 번호이동·eSIM·유심 셀프개통까지 한 곳에 정리했습니다.',
        f'요금제 {len(ROWS):,}개 · 통신사 {len(CARRIERS)}개사 · {DATADATE} 기준',
        f'<a class="maincta" href="{prefix}" data-ap-clk="guide">알뜰픽 메인 앱에서 전체 요금제 비교하기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">수집 요금제</div><div class="tv">{len(ROWS):,}개</div><div class="ts">{len(CARRIERS)}개사 · 최저 {won(min_all)}원~</div></div>
      <div class="tile"><div class="tl">평생할인 요금제</div><div class="tv">{n_life:,}개</div><div class="ts">최저 {won(LIFE_ROWS[0][10])}원~</div></div>
      <div class="tile"><div class="tl">기간할인 요금제</div><div class="tv">{len(PROMO_ROWS):,}개</div><div class="ts">할인 종료 후 정가 확인</div></div>
      <div class="tile"><div class="tl">0원 요금제</div><div class="tv">{n_free:,}개</div><div class="ts">조건·유심비 확인</div></div>
    </div>
  </section>

  <section class="intro" aria-label="가이드 소개">
    <p><b>알뜰픽 가이드</b>는 알뜰폰 요금제를 고를 때 필요한 비교 기준을 실제 수집 데이터({DATADATE} 기준 {len(ROWS):,}개·{len(CARRIERS)}개사)로 정리한 페이지입니다. 아래 {len(guide_cards)}편 가이드에서 최저가, 평생·기간할인 계산법, 무제한(QoS) 속도별 최저가, 1만 원 이하·1만~2만원대, 10GB~15GB·100GB 이상·5G, 통화 무제한 저용량, 자급제폰 조합, eSIM·듀얼심, 효도폰, 인터넷 결합, 셀프개통을 차례로 확인하세요.</p>
  </section>

  <section id="guides"><h2 class="sec-h2">알뜰폰 가이드 {len(guide_cards)}편</h2>
    <div class="gsteps">{gcards}</div>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# ---------- 가이드 2: /guide/best-2026-12/ ----------
def build_guide_best():
    gslug = 'guide/best-2026-12'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    y, m = DATADATE.split('-')[0], DATADATE.split('-')[1]
    ymtxt = f'{y}년 {int(m)}월'

    sections = [
        ('0원·초저가 요금제', '0원~1,000원', lambda r: r[10] <= 1000, 'free', '월 1,000원 이하 초저가 구간'),
        ('5GB 이상', '5GB 이상', lambda r: r[5] >= 5, '5gb', '월 5GB 이상'),
        ('10GB 이상', '10GB 이상', lambda r: r[5] >= 10, '10gb', '월 10GB 이상'),
        ('15GB 이상', '15GB 이상', lambda r: r[5] >= 15, '15gb', '월 15GB 이상'),
        ('71GB 이상 (11GB+일2GB)', '71GB 이상', lambda r: r[5] >= 71, '71gb', '월 71GB 이상 고용량'),
        ('100GB 이상', '100GB 이상', lambda r: r[5] >= 100, '100gb', '월 100GB 이상 대용량'),
        ('180GB 이상', '180GB 이상', g.PAGE_BY_SLUG['180gb']['filt'], '180gb', '월 180GB 이상'),
        ('평생요금제', '평생할인', g.is_life, 'lifetime', '할인 기간 없이 평생 같은 월 요금'),
    ]
    table_rows = []
    secs = []
    for label, short, fn, slug, sub in sections:
        rows = sorted([r for r in ROWS if fn(r)], key=g.sortkey)
        if not rows:
            continue
        n = len(rows); mn = rows[0][10]; b = rows[0]
        table_rows.append(
            f'<tr><th>{esc(label)}</th><td>{n:,}개</td><td>월 {won(mn)}원</td>'
            f'<td>{esc(CARRIERS[b[0]])} {esc(str(b[3])[:36])}</td>'
            f'<td><a href="../../{slug}/">보기 →</a></td></tr>')
        top = rows[:5]
        cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(top))
        secs.append(
            f'<section id="best-{slug}"><h2 class="sec-h2">{ymtxt} {esc(label)} 최저가 TOP {len(top)}</h2>'
            f'<p class="note">{esc(sub)} 요금제 {n:,}개 중 현재 월 요금이 낮은 순서로 {len(top)}개입니다. 같은 가격이면 데이터가 많은 순서이고, '
            f'‘12개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함합니다. 전체 {n:,}개는 '
            f'<a href="../../{slug}/">{esc(short)} 전체 보기 →</a></p>'
            f'<div class="plist" role="list" aria-label="{esc(label)} 최저가">{cards}</div></section>')

    b0 = sorted([r for r in ROWS if r[10] <= 1000], key=g.sortkey)[0]
    b10 = sorted([r for r in ROWS if r[5] >= 10], key=g.sortkey)[0]
    b100 = sorted([r for r in ROWS if r[5] >= 100], key=g.sortkey)[0]
    qa = [
        (f'{ymtxt} 가장 싼 알뜰폰 요금제는?',
         f'{DATADATE} 기준 수집 요금제 {len(ROWS):,}개 중 가장 싼 요금제는 {CARRIERS[b0[0]]} {b0[3]}({b0[4]}) 월 {won(b0[10])}원입니다. '
         f'그다음으로 0~1,000원 초저가 요금제가 {len([r for r in ROWS if r[10] <= 1000]):,}개 있습니다. '
         f'초저가 요금제는 할인 기간·조건·유심비가 요금제마다 다르므로 신청 전 공식 페이지에서 확인하세요.'),
        (f'10GB 이상 알뜰폰 최저가는?',
         f'{DATADATE} 기준 월 10GB 이상 요금제 중 가장 싼 요금제는 {CARRIERS[b10[0]]} {b10[3]} 월 {won(b10[10])}원입니다. '
         f'12개월 총액은 {won(g.total_for(b10, 12))}원입니다. 10GB 이상 요금제는 모두 {len([r for r in ROWS if r[5] >= 10]):,}개입니다.'),
        (f'100GB 이상 대용량 알뜰폰 최저가는?',
         f'{DATADATE} 기준 월 100GB 이상 요금제 중 가장 싼 요금제는 {CARRIERS[b100[0]]} {b100[3]} 월 {won(b100[10])}원입니다. '
         f'12개월 총액은 {won(g.total_for(b100, 12))}원이며, 100GB 이상 요금제는 {len([r for r in ROWS if r[5] >= 100]):,}개입니다.'),
        ('이 최저가는 언제 기준이고, 바뀌나요?',
         f'{DATADATE} 04:30 KST 수집 데이터 기준입니다. 알뜰픽은 매일 새벽 요금제 데이터를 갱신하고 이 페이지도 함께 다시 만듭니다. '
         f'통신사 프로모션에 따라 가격·혜택이 달라질 수 있으니 가입 전 각 통신사 공식 채널에서 최종 조건을 확인하세요.'),
    ]
    title = f'{ymtxt} 알뜰폰 최저가 총정리 — 구간별 최저 요금제 비교 | 알뜰픽'
    desc = (f'{ymtxt} 알뜰폰 최저가 총정리. {DATADATE} 기준 {len(ROWS):,}개 요금제에서 0원·초저가, 5GB·10GB·15GB·71GB·100GB·180GB 이상과 '
            f'평생요금제까지 구간별 최저 요금제를 정리했습니다.')
    keywords = f'{ymtxt} 알뜰폰 최저가, 알뜰폰 최저가 총정리, 알뜰폰 요금제 추천, 알뜰폰 10GB, 알뜰폰 15GB, 알뜰폰 100GB, 알뜰폰 평생요금제, 알뜰폰 0원, 알뜰픽'
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': f'{ymtxt} 최저가 총정리', 'item': anchor},
    ], qa, kind='Article')

    head = guide_header(
        gslug,
        f'<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">{ymtxt} 최저가 총정리</span>',
        f'{ymtxt} · 알뜰폰 최저가 총정리',
        f'{ymtxt} 알뜰폰 최저가 총정리',
        f'{DATADATE} 기준 알뜰폰 요금제 {len(ROWS):,}개·{len(CARRIERS)}개사 데이터에서 구간별 가장 싼 요금제를 골랐습니다. 0원·초저가부터 평생요금제까지 한 번에 비교하세요.',
        f'{len(ROWS):,}개 · {len(CARRIERS)}개사 · {DATADATE} 04:30 KST 기준',
        f'<a class="maincta" href="../../" data-ap-clk="guide">알뜰픽 메인 앱에서 내 조건으로 찾기 →</a>', prefix)

    extra = f"""
  <section class="intro" aria-label="요약 설명">
    <p><b>{ymtxt} 알뜰폰 최저가</b>를 구간별로 정리했습니다. 각 구간의 ‘최저 월 요금’은 통신사 표시 할인가 기준이고, ‘12개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함합니다. 할인 기간이 끝나면 오르는 금액도 함께 확인하세요.</p>
  </section>

  <section id="summary-table"><h2 class="sec-h2">{ymtxt} 구간별 최저가 한눈에 보기</h2>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>구간</th><th>요금제 수</th><th>최저 월 요금</th><th>최저 요금제</th><th>전체</th></tr></thead>
    <tbody>{''.join(table_rows)}</tbody></table></div>
    <p class="note">같은 가격이면 데이터가 많은 순서입니다. 구간별 전체 목록은 표의 ‘보기’ 링크에서 확인할 수 있습니다.</p>
  </section>

  {''.join(secs)}

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>가입 전 꼭 확인하세요</h3>
      <p class="small">이 페이지 수치는 {DATADATE} 수집 기준이며 통신사 프로모션에 따라 바뀔 수 있습니다. 기간할인 요금제는 할인 종료 후 정가로 오르며, ‘12개월 총액’은 할인 기간은 현재 월 요금, 할인 종료 후 정가, 확인된 유심비(1회)를 포함합니다. 가입 전 각 통신사 공식 채널에서 최종 조건을 확인하세요.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# ---------- 가이드 3: /guide/lifetime-vs-promo/ ----------
def build_guide_lifetime():
    gslug = 'guide/lifetime-vs-promo'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    n_life = len(LIFE_ROWS)
    n_promo = len(PROMO_ROWS)
    n_nodisc = len([r for r in ROWS if r[12] <= r[10]])
    lb = LIFE_ROWS[0]

    # 구간별 평생 vs 기간할인 실제 비교
    brackets = [
        ('전체', lambda r: True),
        ('10GB 이상', lambda r: r[5] >= 10),
        ('15GB 이상', lambda r: r[5] >= 15),
        ('100GB 이상', lambda r: r[5] >= 100),
    ]
    cmp_rows = []
    examples = []
    for label, fn in brackets:
        life = next((r for r in LIFE_ROWS if fn(r)), None)
        promo = next((r for r in PROMO_ROWS if fn(r)), None)
        if life:
            cmp_rows.append(
                f'<tr><th>{esc(label)}</th><td><b>평생</b> · {esc(CARRIERS[life[0]])} {plan_link_or_text(life, 34)}</td>'
                f'<td>월 {won(life[10])}원</td><td>—</td>'
                f'<td>{won(g.total_for(life, 12))}원</td><td>{won(g.total_for(life, 24))}원</td><td>{won(g.total_for(life, 36))}원</td></tr>')
        if promo:
            pm = promo[11]
            cmp_rows.append(
                f'<tr><th>{esc(label)}</th><td><b>기간할인</b> · {esc(CARRIERS[promo[0]])} {plan_link_or_text(promo, 34)}</td>'
                f'<td>월 {won(promo[10])}원</td><td>{pm}개월 후 월 {won(promo[12])}원</td>'
                f'<td>{won(g.total_for(promo, 12))}원</td><td>{won(g.total_for(promo, 24))}원</td><td>{won(g.total_for(promo, 36))}원</td></tr>')
        if life and promo:
            examples.append((label, life, promo))

    ex_paras = []
    for label, life, promo in examples[:3]:
        l36 = g.total_for(life, 36); p36 = g.total_for(promo, 36)
        diff = p36 - l36
        if diff > 0:
            verdict = f'36개월 총액은 평생요금제가 {won(diff)}원 저렴합니다'
        elif diff < 0:
            verdict = f'36개월 총액은 기간할인 요금제가 {won(-diff)}원 저렴합니다(할인 기간 {promo[11]}개월 기준)'
        else:
            verdict = '36개월 총액은 같습니다'
        ex_paras.append(
            f'<p><b>{esc(label)} 예시</b> — 평생요금제 {esc(CARRIERS[life[0]])} {esc(str(life[3])[:34])}(월 {won(life[10])}원)은 '
            f'36개월 총 {won(l36)}원, 기간할인 요금제 {esc(CARRIERS[promo[0]])} {esc(str(promo[3])[:34])}'
            f'(월 {won(promo[10])}원 → {promo[11]}개월 후 월 {won(promo[12])}원)은 36개월 총 {won(p36)}원으로 '
            f'계산되어, {verdict}.</p>')

    top_life = LIFE_ROWS[:10]
    life_cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(top_life))

    qa = [
        ('알뜰폰 평생요금제가 뭔가요?',
         f'평생요금제(평생할인)는 정해진 할인 기간이 없이 같은 월 요금이 계속 유지되는 표기 기준의 요금제입니다. '
         f'{DATADATE} 기준 수집 요금제 {len(ROWS):,}개 중 평생할인 요금제는 {n_life:,}개이고, 가장 싼 평생할인 요금제는 '
         f'{lb[3]} 월 {won(lb[10])}원입니다. 다만 데이터·통화 조건과 유심비는 요금제마다 다르니 확인이 필요합니다.'),
        ('기간할인 요금제는 언제 오르나요?',
         f'할인 기간(예: 6·12·24개월)이 끝난 다음 달부터 통신사 정가로 오릅니다. {DATADATE} 기준 기간할인 요금제는 {n_promo:,}개이며, '
         f'요금제마다 할인 기간과 종료 후 정가가 다릅니다. 알뜰픽 표의 ‘할인 후 정가’와 ‘12개월 총액’을 함께 보세요.'),
        ('24개월 총액은 어떻게 계산하나요?',
         'm개월 총액 = 현재 월 요금 × 할인 기간(또는 m) + 할인 종료 후 정가 × (m − 할인 기간) + 확인된 유심비(1회)입니다. '
         '평생요금제는 할인 종료가 없어 현재 월 요금 × m에 유심비(1회)를 더합니다. 알뜰픽 메인 앱에서 사용 기간을 6·12·18·24·36개월로 바꿔 비교할 수 있습니다.'),
        ('평생요금제를 고를 때 주의할 점은?',
         '평생이라는 표기는 해당 요금제의 할인 기간이 없다는 의미이며, 데이터 제공량·통화·부가 혜택과 유심·eSIM 비용은 요금제마다 다릅니다. '
         '또한 통신사 정책·프로모션은 변경될 수 있으므로 가입 전 약관과 공식 안내에서 ‘평생’ 조건이 유지되는 범위를 확인하세요.'),
    ]
    title = '알뜰폰 평생요금제 vs 기간할인 요금제 차이·24개월 총액 계산법 | 알뜰픽'
    desc = (f'알뜰폰 평생요금제 {n_life:,}개와 기간할인 요금제 {n_promo:,}개의 차이, 12·24·36개월 총액 계산법을 실제 요금제 예시로 비교. '
            f'{DATADATE} 기준 최저가는 평생 {won(lb[10])}원~.')
    keywords = '알뜰폰 평생요금제, 평생요금제 차이, 알뜰폰 기간할인, 알뜰폰 24개월 총액, 평생요금제 계산, 알뜰폰 할인 종료, 알뜰요금제, 알뜰픽'
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': '평생요금제 vs 기간할인', 'item': anchor},
    ], qa, kind='Article')

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">평생요금제 vs 기간할인</span>',
        '평생요금제 vs 기간할인 · 계산법',
        '알뜰폰 평생요금제 vs 기간할인 요금제 차이·계산법',
        '평생요금제는 할인 기간 없이 같은 월 요금이 유지되고, 기간할인 요금제는 정해진 기간이 끝나면 정가로 오릅니다. 실제 요금제로 12·24·36개월 총액을 계산해 비교했습니다.',
        f'평생할인 {n_life:,}개 · 기간할인 {n_promo:,}개 · {DATADATE} 기준',
        f'<a class="maincta" href="../../lifetime/" data-ap-clk="guide">평생요금제 최저가 전체 보기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">평생할인 요금제</div><div class="tv">{n_life:,}개</div><div class="ts">최저 {won(lb[10])}원~</div></div>
      <div class="tile"><div class="tl">기간할인 요금제</div><div class="tv">{n_promo:,}개</div><div class="ts">할인 종료 후 정가로 인상</div></div>
      <div class="tile"><div class="tl">할인 없는 요금제</div><div class="tv">{n_nodisc:,}개</div><div class="ts">현재 월 요금 = 정가</div></div>
      <div class="tile"><div class="tl">기준일</div><div class="tv">{DATADATE}</div><div class="ts">수집·중복 병합 기준</div></div>
    </div>
  </section>

  <section class="intro" aria-label="핵심 차이">
    <p><b>평생요금제</b>는 할인 기간이 없어 현재 월 요금이 계속 유지되는 표기 기준의 요금제입니다({n_life:,}개). <b>기간할인 요금제</b>는 6·12·24개월 등 할인 기간이 지나면 정가로 올라갑니다({n_promo:,}개). 겉으로 보이는 현재 월 요금만 비교하면 기간할인 요금제가 싸 보일 수 있으므로, 실제 쓸 기간의 총액으로 비교해야 합니다.</p>
    <p><b>총액 계산법</b> — m개월 총액 = 현재 월 요금 × 할인 기간(또는 m) + 할인 종료 후 정가 × (m − 할인 기간) + 확인된 유심비(1회). 평생요금제는 할인 종료가 없어 현재 월 요금 × m + 유심비(1회)입니다. 알뜰픽 표의 ‘12개월 총액’도 같은 방식으로 계산합니다.</p>
  </section>

  <section id="compare-table"><h2 class="sec-h2">평생요금제 vs 기간할인 실제 비교</h2>
    <p class="note">구간별로 평생할인 요금제와 기간할인 요금제에서 각각 현재 월 요금이 가장 낮은 요금제 1개씩을 골라 12·24·36개월 총액을 계산했습니다. 할인 기간·정가·유심비가 요금제마다 다르므로 표를 함께 확인하세요.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>구간</th><th>요금제</th><th>현재 월 요금</th><th>할인 종료 후</th><th>12개월 총액</th><th>24개월 총액</th><th>36개월 총액</th></tr></thead>
    <tbody>{''.join(cmp_rows)}</tbody></table></div>
    <div class="box"><h3>계산 예시</h3>{''.join(ex_paras)}</div>
  </section>

  <section id="life-top"><h2 class="sec-h2">평생요금제 최저가 TOP {len(top_life)}</h2>
    <p class="note">평생할인 요금제 {n_life:,}개 중 현재 월 요금이 낮은 순서로 {len(top_life)}개입니다. 같은 가격이면 데이터가 많은 순서이고, 전체 목록은 <a href="../../lifetime/">평생요금제 전체 보기 →</a>에서 확인하세요.</p>
    <div class="plist" role="list" aria-label="평생요금제 최저가">{life_cards}</div>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>가입 전 꼭 확인하세요</h3>
      <p class="small">‘평생’ 표기는 수집 시점의 요금제 표기 기준이며, 데이터·통화·부가 혜택과 유심·eSIM 비용은 요금제마다 다릅니다. 통신사 정책과 프로모션은 변경될 수 있으므로 가입 전 공식 약관과 안내에서 최종 조건을 확인하세요. 데이터 기준일 {DATADATE}.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# ---------- 가이드 4: /guide/internet-bundle/ ----------
def build_guide_bundle():
    gslug = 'guide/internet-bundle'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    nU = len(COMB['uplus']['strict']); nS = len(COMB['skb']['strict']); nK = len(COMB['kt']['strict'])
    carU = len({x['r'][0] for x in COMB['uplus']['strict']})
    carS = len({x['r'][0] for x in COMB['skb']['strict']})
    minU = COMB['uplus']['strict'][0]['r'][10] if nU else 0
    minS = COMB['skb']['strict'][0]['r'][10] if nS else 0
    ci = g.COMBINE_INFO

    qa = [
        ('알뜰폰도 집 인터넷과 결합할 수 있나요?',
         '통신 3사 모두 알뜰폰 인터넷 결합 상품이 있습니다. SK브로드밴드는 SKT망 알뜰폰 9개사와 알뜰한 결합, KT는 KT망 제휴 22개사와 인터넷–MVNO 이동전화 결합, '
         'LG U+는 제휴 알뜰폰 후불 요금제와 참 쉬운 가족 결합을 제공합니다. 할인은 알뜰폰 요금이 아니라 인터넷 요금에서 빠집니다.'),
        ('인터넷 통신사별 할인 금액은 얼마인가요?',
         f'SK브로드밴드: {ci["skb"]["discount"]}. KT: {ci["kt"]["discount"]}. LG U+: {ci["uplus"]["discount"]}.'),
        ('요금제 단위로 결합 가능한 알뜰폰 요금제는 몇 개인가요?',
         f'{DATAMATE_TXT()} 기준 LG U+ 요금제 단위 확인 {nU:,}개({carU}개사), SKT·SKB 확인 {nS:,}개({carS}개사), KT는 요금제 단위 확인 중(0건)입니다. '
         'LG U+는 공식 최소 데이터 스펙(LTE 11GB+·매일 5GB / 5G 9GB+)을 충족한 요금제만 기본 목록에 담았습니다.'),
        ('결합은 어떻게 신청하나요?',
         'SK브로드밴드는 신규 가입 상담 또는 고객센터(106), KT는 해당 알뜰폰 사업자 고객센터(KT 인터넷 개통 익월 말까지), '
         'LG U+는 고객센터(101) 또는 U+one 앱에서 신청합니다. 신청 전 내 알뜰폰 요금제가 실제 결합 대상인지 사업자에 확인하세요.'),
    ]
    table = (
        '<div class="tablewrap"><table class="dtable"><thead><tr><th>구분</th><th>SKT·SKB</th><th>LG U+</th><th>KT</th></tr></thead><tbody>'
        '<tr><th>상품명</th><td>알뜰한 결합</td><td>참 쉬운 가족 결합</td><td>인터넷–MVNO 이동전화 결합</td></tr>'
        '<tr><th>대상 알뜰폰</th><td>SKT망 9개사</td><td>제휴 34개 법인 후불 요금제</td><td>KT망 제휴 22개사</td></tr>'
        '<tr><th>인터넷 요금 할인(3년)</th><td>100M 4,400 · 500M 11,000 · 1G 13,200원<br>B tv +1,100원</td>'
        '<td>100/200M 5,500 · 500M 9,900 · 1G 13,200원<br>U+ 휴대폰 결합 시 +440원</td>'
        '<td>슬림 3,300 · 슬림플러스 9,350<br>베이직·에센스 등 11,000 · 슈퍼프리미엄 16,500원</td></tr>'
        '<tr><th>신청 조건</th><td>1년 이상 신규·재약정 · 동일 개인 명의</td><td>U+ 인터넷 100M 이상 · 본인/가족 알뜰폰</td>'
        '<td>인터넷 신규 가입 후 익월 말까지 · 1회선</td></tr>'
        '<tr><th>최소 데이터 스펙</th><td>공식 기준 없음</td><td>LTE 11GB+·매일 5GB / 5G 9GB+</td><td>공식 기준 없음(요금제별 확인 필요)</td></tr>'
        f'<tr><th>요금제 단위 확인</th><td>{nS:,}개</td><td>{nU:,}개</td><td>확인 중(0건)</td></tr>'
        '</tbody></table></div>')

    ispcards = (
        '<div class="ispcards">'
        f'<a class="ispcard" href="../../combine/skb/"><span class="ih"><span class="dot skt"></span>SKT · SKB</span>'
        f'<span class="iprog">SK브로드밴드 알뜰한 결합</span><span class="inum">요금제 단위 확인 {nS:,}개</span>'
        f'<span class="idesc">SKT망 9개사 공식 · 인터넷 요금 월 최대 13,200원 할인 · 최저 월 {won(minS) if nS else 0}원~</span>'
        '<span class="igo">자세히 보기 →</span></a>'
        f'<a class="ispcard" href="../../combine/uplus/"><span class="ih"><span class="dot lgu"></span>LG U+</span>'
        f'<span class="iprog">LG U+ 참 쉬운 가족 결합</span><span class="inum">요금제 단위 확인 {nU:,}개</span>'
        f'<span class="idesc">제휴 34개 법인 · 인터넷 요금 월 최대 13,200원 할인 · 공식 스펙 LTE 11GB+·매일 5GB / 5G 9GB+ · 최저 월 {won(minU) if nU else 0}원~</span>'
        '<span class="igo">자세히 보기 →</span></a>'
        '<a class="ispcard" href="../../combine/kt/"><span class="ih"><span class="dot kt"></span>KT</span>'
        '<span class="iprog">KT 인터넷–MVNO 이동전화 결합</span><span class="inum">요금제 단위 확인 중</span>'
        '<span class="idesc">KT망 제휴 22개사 · 인터넷 요금 월 최대 16,500원 할인 · 신규 가입 후 익월 말까지·1회선</span>'
        '<span class="igo">자세히 보기 →</span></a>'
        '</div>')

    def top_block(key, recs, title):
        if not recs:
            return ''
        top = recs[:5]
        cards = ''.join(g.card_html(r, i + 1, {'badge_fn': None}) for i, r in enumerate(top))
        link = f'../../combine/{key}/'
        return (f'<section id="top-{key}"><h2 class="sec-h2">{esc(title)} TOP {len(top)}</h2>'
                f'<p class="note">요금제 단위로 공식 확인된 요금제 {len(recs):,}개 중 현재 월 요금이 낮은 순서로 {len(top)}개입니다. '
                f'전체 목록은 <a href="{link}">인터넷 결합 상세 페이지 →</a>에서 확인하세요.</p>'
                f'<div class="plist" role="list" aria-label="{esc(title)}">{cards}</div></section>')

    top_u = top_block('uplus', [x['r'] for x in COMB['uplus']['strict']], 'LG U+ 인터넷 결합 확인 요금제')
    top_s = top_block('skb', [x['r'] for x in COMB['skb']['strict']], 'SKT·SKB 인터넷 결합 확인 요금제')

    title = 'SK·KT·LG 인터넷 결합 되는 알뜰폰 비교 가이드 — 할인·조건 총정리 | 알뜰픽'
    desc = (f'SK브로드밴드·KT·LG U+ 인터넷과 요금제 단위로 공식 확인된 알뜰폰 결합 요금제를 비교. '
            f'LG U+ {nU:,}개·SKT·SKB {nS:,}개 확인, KT는 요금제 단위 확인 중. 인터넷 요금 할인 금액과 조건 정리.')
    keywords = '알뜰폰 인터넷 결합, SK브로드밴드 알뜰한 결합, LG U+ 참 쉬운 가족 결합, KT 인터넷 결합 알뜰폰, 알뜰폰 결합 요금제, 인터넷 결합 할인, 알뜰픽'
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': '인터넷 결합 가이드', 'item': anchor},
    ], qa, kind='Article')

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">인터넷 결합 가이드</span>',
        '알뜰폰 인터넷 결합 · 공식 확인 기준',
        'SK·KT·LG 인터넷 결합 되는 알뜰폰 비교 가이드',
        '집 인터넷이 SK브로드밴드·KT·LG U+ 중 어디든, 요금제 단위로 공식 결합이 확인된 알뜰폰 요금제와 통신사별 인터넷 요금 할인·신청 조건을 비교했습니다.',
        f'LG U+ {nU:,}개 · SKT·SKB {nS:,}개 확인 · KT 확인 중 · {COMB_DATE} 기준',
        f'<a class="maincta" href="../../combine/" data-ap-clk="combine">인터넷 결합 요금제 전체 보기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="집 인터넷별 결합 요금제">
    {ispcards}
  </section>

  <section class="intro" aria-label="결합 구조">
    <p><b>알뜰폰 인터넷 결합</b>은 할인이 알뜰폰 요금이 아니라 집 인터넷 요금에서 빠지는 구조입니다. 통신사마다 제휴 알뜰폰 사업자, 최소 데이터 스펙, 신청 기한·명의 조건이 다르며, 같은 사업자라도 요금제별 결합 대상이 다릅니다. 알뜰픽은 요금제 안내에 결합 혜택이 표기되고 공식 스펙을 충족한 요금제만 ‘요금제 단위 확인’으로 기본 노출합니다.</p>
  </section>

  <section class="rules" aria-label="통신사별 결합 조건 비교">
    <h2 class="sec-h2">SKT·SKB · LG U+ · KT 인터넷 결합 한눈에 비교</h2>
    <div class="box">
      {table}
      <p class="small">각 통신사 공식 안내(확인일 {COMB_DATE}) 기준. 약정 기간·가입 시점·명의 조건이 다르며, 최종 결합 조건은 가입 전 각 통신사 공식 페이지에서 확인하세요.</p>
    </div>
  </section>

  {top_u}
  {top_s}

  <section class="disclaimer">
    <div class="box warn"><h3>결합 가능 여부를 이렇게 구분했습니다</h3>
      <p class="small">‘요금제 단위 확인’은 해당 알뜰폰 요금제 안내에 인터넷 결합 혜택이 표기되고(예: 알닷 알뜰폰+인터넷/IPTV 결합 요금제, SK브로드밴드 인터넷 결합 할인), LG U+는 공식 최소 데이터 스펙까지 충족한 경우만 기본 목록에 담았습니다. 사업자 이름만 공식 제휴사인 요금제는 ‘요금제 단위 확인 필요’로 따로 구분하며, 초저가·특화 요금제를 일괄 ‘결합 가능’으로 표시하지 않습니다.</p>
    </div>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


def DATAMATE_TXT():
    return DATADATE


# ---------- 가이드 5: /guide/self-activation/ ----------
def build_guide_activation():
    gslug = 'guide/self-activation'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    n_esim = len(ESIM_ROWS)
    n_usim = len(USIMFREE_ROWS)
    n_free = len(g.SUBS['free'][0])

    steps = [
        ('요금제와 망 고르기',
         f'알뜰픽에서 데이터 구간·통화·기간별 총액을 비교해 요금제를 고릅니다. SKT망·KT망·LG U+망 중 내 지역과 기기에서 잘 터지는 망인지도 확인하세요. '
         f'{DATADATE} 기준 수집 요금제는 {len(ROWS):,}개, 그중 eSIM 표기 {n_esim:,}개·유심 무료 표기 {n_usim:,}개입니다.'),
        ('기존 통신사 조건 확인하기',
         '번호이동 전 기존 통신사 앱이나 고객센터(114)에서 약정 기간, 할인반환금·위약금, 단말기 할부금, 결합상품(인터넷·TV·가족결합) 가입 여부를 확인합니다. '
         '할부금은 번호이동 후에도 남을 수 있고, 결합상품은 해지되거나 할인이 바뀔 수 있습니다.'),
        ('유심·eSIM 준비하기',
         f'일반 유심·NFC 유심은 요금제마다 무료 여부가 다르며, 유심 무료 혜택 표기 요금제는 {n_usim:,}개입니다. eSIM은 기기가 지원해야 하고, '
         f'통신사·요금제별로 발급 가능 여부가 다르므로 신청 화면에서 확인하세요(eSIM 표기 요금제 {n_esim:,}개).'),
        ('셀프개통 진행하기',
         '통신사 공식몰·공식 앱의 셀프개통 메뉴에서 본인인증(신분증·명의 확인), 번호이동 동의, 유심 등록·eSIM 프로파일 다운로드 순서로 진행합니다. '
         '번호이동은 기존 통신사가 이용 중인 시간과 신청 시간에 따라 제한될 수 있으니 안내 문구를 확인하세요.'),
        ('개통 후 확인하기',
         '전화·문자·데이터가 정상인지 확인하고, 기존 자동납부·결제수단을 정리합니다. 인터넷·TV 결합을 유지하려면 새 요금제가 결합 대상인지 미리 사업자와 통신사에 확인해 두세요.'),
    ]
    step_html = ''.join(
        f'<div class="gstep"><h3><span class="sn">{i + 1}</span>{esc(t)}</h3><p>{esc(d)}</p></div>'
        for i, (t, d) in enumerate(steps))

    qa = [
        ('알뜰폰 셀프개통에 필요한 것은?',
         '본인 명의 신분증, 본인인증이 가능한 휴대폰, 결제수단, 개통할 유심(또는 eSIM 지원 기기)이 필요합니다. '
         '번호이동이면 기존 통신사의 약정·할부·결합 여부도 먼저 확인하세요. 통신사·요금제별로 요구 서류나 절차가 다를 수 있습니다.'),
        ('번호이동하면 기존 할인·결합이 어떻게 되나요?',
         '기존 통신사의 가족결합·인터넷/TV 결합·제휴카드 할인 등은 번호이동과 함께 해지되거나 조건이 바뀔 수 있습니다. '
         '할인반환금·위약금이 나올 수 있으므로 개통 전에 기존 통신사 고객센터(114)와 집 인터넷 통신사에서 확인하세요.'),
        ('eSIM과 유심 중 무엇이 좋나요?',
         'eSIM은 유심 칩을 산 후 끼우지 않고 프로파일을 내려받아 개통하며 기기 호환과 통신사·요금제 지원 여부가 필요합니다. '
         '유심은 기기를 바꿔가며 쓸 때 옮기기 쉽지만 분실·훼손 시 재발급 비용이 들 수 있습니다. 요금제별 eSIM 비용·유심비를 비교하세요.'),
        ('셀프개통이 안 되면 어떻게 하나요?',
         '본인인증 실패, 유심 미등록, 기존 통신사 해지 지연, 번호이동 가능 시간 제한 등 원인이 다양합니다. '
         '먼저 신청 화면의 안내 문구를 확인하고, 해결되지 않으면 해당 알뜰폰 사업자 고객센터에 문의하세요. 알뜰픽은 개통을 대행하지 않습니다.'),
    ]
    title = '알뜰폰 번호이동·eSIM·유심 셀프개통 체크리스트 (2026년 12월) | 알뜰픽'
    desc = (f'알뜰폰 번호이동·eSIM·유심 셀프개통 전 확인사항과 단계별 체크리스트. 기존 약정·할부·결합 주의, 준비물, '
            f'eSIM 표기 요금제 {n_esim:,}개·유심 무료 표기 {n_usim:,}개 ({DATADATE} 기준).')
    keywords = '알뜰폰 셀프개통, 알뜰폰 번호이동, 알뜰폰 eSIM, 알뜰폰 유심, 유심 셀프개통, eSIM 개통 방법, 번호이동 주의사항, 알뜰픽'
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': '셀프개통 체크리스트', 'item': anchor},
    ], qa, kind='Article')

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">셀프개통 체크리스트</span>',
        '셀프개통 · 번호이동·eSIM·유심',
        '알뜰폰 번호이동·eSIM·유심 셀프개통 체크리스트',
        '알뜰폰 셀프개통 전에 확인할 기존 약정·할부·결합 조건과 준비물, 유심·eSIM 차이, 단계별 체크리스트를 정리했습니다.',
        f'eSIM 표기 요금제 {n_esim:,}개 · 유심 무료 표기 {n_usim:,}개 · {DATADATE} 기준',
        f'<a class="maincta" href="../../esim/" data-ap-clk="guide">eSIM 알뜰폰 요금제 보기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">eSIM 표기 요금제</div><div class="tv">{n_esim:,}개</div><div class="ts">요금제명 기준</div></div>
      <div class="tile"><div class="tl">유심 무료 표기</div><div class="tv">{n_usim:,}개</div><div class="ts">유심비 0원·혜택 포함</div></div>
      <div class="tile"><div class="tl">0원 요금제</div><div class="tv">{n_free:,}개</div><div class="ts">조건·유심비 확인</div></div>
      <div class="tile"><div class="tl">기준일</div><div class="tv">{DATADATE}</div><div class="ts">수집·중복 병합 기준</div></div>
    </div>
  </section>

  <section class="intro" aria-label="개통 전 핵심">
    <p><b>셀프개통</b>은 통신사 공식몰·공식 앱에서 직접 본인인증과 번호이동(또는 신규가입)을 진행하는 방식입니다. 요금제를 고른 뒤에는 기존 통신사의 약정·할부금·결합상품 여부를 먼저 확인하고, 유심(일반·NFC) 또는 eSIM 지원 여부를 확인한 다음 신청하세요.</p>
  </section>

  <section id="prepare"><h2 class="sec-h2">개통 전 준비물</h2>
    <div class="box gold"><h3>이것을 준비하세요</h3>
      <ul class="chk">
        <li>본인 명의 신분증과 본인인증이 가능한 휴대폰</li>
        <li>기존 통신사 앱·고객센터(114)에서 확인한 약정 기간·할인반환금·할부금·결합상품 내역</li>
        <li>개통할 유심(일반/NFC) 또는 eSIM 지원 기기 — 기기 호환·통신사 지원 여부 확인</li>
        <li>요금 결제 수단과 번호이동 시 필요한 기존 통신사 인증 정보</li>
      </ul>
    </div>
  </section>

  <section id="steps"><h2 class="sec-h2">단계별 셀프개통 체크리스트</h2>
    <div class="gsteps">{step_html}</div>
  </section>

  <section id="compare"><h2 class="sec-h2">번호이동 · 기기변경 · 신규가입 차이</h2>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>구분</th><th>번호이동</th><th>기기변경</th><th>신규가입</th></tr></thead><tbody>
      <tr><th>번호</th><td>기존 번호 유지</td><td>기존 번호 유지(같은 통신사)</td><td>새 번호 발급</td></tr>
      <tr><th>기존 약정·결합</th><td>해지·조건 변경 가능 → 위약금·할인반환금 확인</td><td>유지(요금제 변경 시 결합 조건 확인)</td><td>기존 회선과 별개</td></tr>
      <tr><th>주로 쓰는 경우</th><td>통신사·요금제를 바꿀 때</td><td>같은 통신사에서 요금제만 바꿀 때</td><td>회선을 추가할 때</td></tr>
    </tbody></table></div>
    <p class="note">통신사·요금제마다 명칭과 처리 방식이 다를 수 있으니 신청 화면의 안내를 기준으로 확인하세요.</p>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>개통 전 꼭 확인하세요</h3>
      <p class="small">이 페이지는 일반적인 셀프개통 절차와 확인사항을 정리한 안내이며, 통신사·요금제별 세부 조건은 다를 수 있습니다. 위약금·할인반환금·결합 해지 조건은 반드시 기존 통신사와 집 인터넷 통신사에서 확인하세요. 알뜰픽은 통신사를 대행하거나 제휴 관계가 없습니다. 수치 기준일 {DATADATE}.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# =====================================================================
# 롱테일 SEO 비교 가이드 5종 (2026-12-25 신설)
#   /guide/unlimited-plans/  — 무제한 요금제(QoS 1·3·5·10Mbps) 최저가, 평생 vs 기간할인
#   /guide/budget-under-10k/ — 월 1만 원 이하 알뜰폰 요금제 최저가
#   /guide/phone-plus-mvno/  — 자급제폰 21종 + 알뜰폰 조합 24개월 총액 비교
#   /guide/dual-sim/         — eSIM·듀얼심 요금제 비교
#   /guide/senior-plans/     — 어르신·효도폰(통화 무제한·소량 데이터) 최저가
# =====================================================================
GEN_DATE = g.GEN_DATE
QOS_SPEEDS = ['1Mbps', '3Mbps', '5Mbps', '10Mbps', '400Kbps', '200Kbps']
QOS_MAIN = ['1Mbps', '3Mbps', '5Mbps', '10Mbps']
QOS_SLUG = {'1Mbps': '1mbps', '3Mbps': '3mbps', '5Mbps': '5mbps', '10Mbps': '10mbps'}
QOS_ETC = sorted([r for r in ROWS if r[6] >= 0 and g.QOS[r[6]] not in QOS_SPEEDS], key=g.sortkey)


def speed_rows(q):
    return sorted([r for r in ROWS if r[6] >= 0 and g.QOS[r[6]] == q], key=g.sortkey)


def full_unlim_rows():
    return sorted([r for r in ROWS if r[6] < 0 and r[5] >= 9999], key=g.sortkey)


def plan_cell(r, cap=30):
    return f'<b>{esc(CARRIERS[r[0]])}</b> {plan_link_or_text(r, cap)}'


def load_phone_gear():
    """index.html의 AP_GEAR_PHONES(자급제폰 21종)에서 목록·참고가·쿠팡 파트너스 링크를 읽어 온다."""
    s = (ROOT / 'index.html').read_text(encoding='utf-8')
    i = s.index('var AP_GEAR_PHONES = [')
    j = s.index('];', i)
    block = s[i:j]
    pat = re.compile(
        r"\{\s*id:'([^']+)',\s*name:'([^']+)',\s*cap:'([^']+)',\s*release:'([^']+)',\s*tag:'([^']+)',\s*price:'([^']+)',\s*"
        r"cats:\[[^\]]*\],\s*img:'([^']+)',\s*alt:'[^']*',\s*q:'([^']*)',\s*url:'([^']+)'")
    out = []
    for m in pat.finditer(block):
        out.append(dict(id=m.group(1), name=m.group(2), cap=m.group(3), release=m.group(4), tag=m.group(5),
                        price=m.group(6), img=m.group(7), q=m.group(8), url=m.group(9)))
    return out


def phone_price_min(price):
    nums = [float(x) for x in re.findall(r'(\d+(?:\.\d+)?)\s*만', price)]
    return int(min(nums) * 10000) if nums else 0


def phone_esim_only():
    """AP_GEAR_PHONES 스펙 문구에 'eSIM 전용'으로 표기된 기종 이름 목록."""
    s = (ROOT / 'index.html').read_text(encoding='utf-8')
    i = s.index('var AP_GEAR_PHONES = [')
    j = s.index('];', i)
    out = []
    for c in s[i:j].split('\n    { id:')[1:]:
        nm = re.search(r"name:'([^']+)'", c)
        if nm and 'eSIM 전용' in c:
            out.append(nm.group(1))
    return out


# ---------- 신규 가이드 6: /guide/unlimited-plans/ ----------
def build_guide_unlimited():
    gslug = 'guide/unlimited-plans'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    unl = sorted([r for r in ROWS if r[6] >= 0 or r[5] >= 9999], key=g.sortkey)
    full = full_unlim_rows()
    by = {q: speed_rows(q) for q in QOS_SPEEDS}
    n_life = len([r for r in unl if g.is_life(r)])
    n_promo = len([r for r in unl if is_promo(r)])
    n_zero = len([r for r in unl if r[10] == 0])
    best = unl[0]
    life_best = next((r for r in unl if g.is_life(r)), None)
    n_etc = len(QOS_ETC) + len(full)

    t1 = []
    for q in QOS_SPEEDS:
        rs = by[q]
        if not rs:
            continue
        b = rs[0]
        lr = [r for r in rs if g.is_life(r)]
        pr = [r for r in rs if is_promo(r)]
        link = f'<a href="../../{QOS_SLUG[q]}/">전체 →</a>' if q in QOS_SLUG else '—'
        life_td = (f'{len(lr):,}개 · 최저 월 {won(lr[0][10])}원' if lr else '없음')
        promo_td = (f'{len(pr):,}개 · 최저 월 {won(pr[0][10])}원' if pr else '없음')
        t1.append(
            f'<tr><th>{q} 무제한</th><td>{len(rs):,}개</td>'
            f'<td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 26)}</span></td>'
            f'<td>{life_td}</td><td>{promo_td}</td><td>{link}</td></tr>')
    if full:
        b = full[0]
        t1.append(
            f'<tr><th>완전 무제한 (QoS 없음)</th><td>{len(full):,}개</td>'
            f'<td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 26)}</span></td>'
            f'<td>{len([r for r in full if g.is_life(r)]):,}개</td><td>{len([r for r in full if is_promo(r)]):,}개</td>'
            f'<td><a href="../../unlimited/">전체 →</a></td></tr>')

    t2 = []
    for q in QOS_MAIN:
        rs = by[q]
        lr = [r for r in rs if g.is_life(r)]
        pr = [r for r in rs if is_promo(r)]
        life = lr[0] if lr else None
        promo = pr[0] if pr else None
        if life:
            t2.append(
                f'<tr><th>{q} · 평생할인</th><td>{plan_cell(life, 26)}</td><td>월 {won(life[10])}원</td><td>평생 이 가격</td>'
                f'<td>{won(g.total_for(life, 12))}원</td><td>{won(g.total_for(life, 24))}원</td></tr>')
        if promo:
            t2.append(
                f'<tr><th>{q} · 기간할인</th><td>{plan_cell(promo, 26)}</td><td>월 {won(promo[10])}원</td>'
                f'<td>{promo[11]}개월 후 정가 {won(promo[12])}원</td>'
                f'<td>{won(g.total_for(promo, 12))}원</td><td>{won(g.total_for(promo, 24))}원</td></tr>')

    secs = []
    for q in QOS_MAIN:
        rs = by[q]
        top = rs[:5]
        cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(top))
        secs.append(
            f'<section id="top-{QOS_SLUG[q]}"><h2 class="sec-h2">{q} 무제한 최저가 TOP {len(top)}</h2>'
            f'<p class="note">{q} 무제한 요금제 {len(rs):,}개 중 현재 월 요금이 낮은 순서로 {len(top)}개입니다. '
            f'‘12개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함하고, 전체 {len(rs):,}개는 '
            f'<a href="../../{QOS_SLUG[q]}/">{q} 무제한 전체 보기 →</a>에서 확인하세요.</p>'
            f'<div class="plist" role="list" aria-label="{q} 무제한 최저가">{cards}</div></section>')

    q1 = by['1Mbps'][0]; q3 = by['3Mbps'][0]; q5 = by['5Mbps'][0]; q10 = by['10Mbps'][0]
    qa = [
        ('알뜰폰 무제한 요금제는 몇 개인가요?',
         f'{DATADATE} 기준 수집 요금제 {len(ROWS):,}개 중 데이터 무제한(QoS 포함) 요금제는 {len(unl):,}개입니다. '
         f'1Mbps {len(by["1Mbps"]):,}개 · 3Mbps {len(by["3Mbps"]):,}개 · 5Mbps {len(by["5Mbps"]):,}개 · 10Mbps {len(by["10Mbps"]):,}개이고, '
         f'400Kbps·200Kbps 등 기타 속도와 QoS 없는 완전 무제한까지 합치면 {len(unl):,}개입니다.'),
        ('1Mbps·3Mbps·5Mbps·10Mbps는 뭐가 다른가요?',
         '데이터를 다 쓴 뒤에도 줄지 않고 계속 쓰는 속도(QoS)입니다. 1Mbps는 카카오톡·지도·음악·저화질 영상에 충분하고, '
         '3Mbps는 480p 수준, 5Mbps는 720p 수준, 10Mbps는 1080p 수준 영상까지 무난하다고 보면 됩니다(체감은 기기·위치·시간대에 따라 다릅니다). '
         '속도가 높을수록 요금도 높은 편입니다.'),
        ('가장 싼 무제한 요금제는?',
         f'{DATADATE} 기준 데이터 무제한 요금제 중 현재 월 요금이 가장 낮은 것은 {CARRIERS[best[0]]} {best[3]}({best[4]}) 월 {won(best[10])}원입니다. '
         + (f'평생할인 무제한 요금제 중 최저가는 {CARRIERS[life_best[0]]} {life_best[3]} 월 {won(life_best[10])}원입니다. ' if life_best else '')
         + f'1Mbps 최저 월 {won(q1[10])}원 · 3Mbps {won(q3[10])}원 · 5Mbps {won(q5[10])}원 · 10Mbps {won(q10[10])}원입니다.'),
        ('무제한 요금제도 평생할인과 기간할인이 나뉘나요?',
         f'네. 데이터 무제한 요금제 {len(unl):,}개 중 평생할인 {n_life:,}개, 기간할인 {n_promo:,}개입니다. '
         f'기간할인 요금제는 할인 기간이 끝나면 정가로 오르므로 위 표의 12·24개월 총액을 함께 비교하세요. '
         '자세한 계산법은 알뜰폰 가이드의 ‘평생요금제 vs 기간할인’ 페이지에서 확인할 수 있습니다.'),
        ('완전 무제한(속도 제한 없는) 요금제도 있나요?',
         (f'있습니다. 속도 제한 없이 데이터가 완전 무제한인 요금제는 {len(full):,}개이며 최저 월 {won(full[0][10])}원부터입니다. '
          f'대부분 월 {won(full[0][10])}원 이상의 5G 고가 요금제이므로, 가격을 낮추려면 QoS 무제한(1·3·5·10Mbps)이 일반적입니다.'
          if full else '수집 데이터에는 없습니다.')),
    ]
    title = '알뜰폰 무제한 요금제 최저가 비교 — 1Mbps·3Mbps·5Mbps·10Mbps QoS 속도별 | 알뜰픽'
    desc = (f'알뜰폰 무제한(QoS) 요금제 {len(unl):,}개를 1Mbps·3Mbps·5Mbps·10Mbps 속도별로 비교. '
            f'{DATADATE} 기준 속도별 최저가와 평생할인·기간할인 분리, 12·24개월 총액까지 정리했습니다.')
    keywords = ('알뜰폰 무제한 요금제, 알뜰폰 무제한, 1Mbps 무제한, 3Mbps 무제한, 5Mbps 무제한, 10Mbps 무제한, '
                '알뜰폰 QoS, 알뜰폰 평생 무제한, 알뜰폰 무제한 최저가, 알뜰픽')
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': '무제한 요금제 최저가', 'item': anchor},
    ], qa, kind='WebPage', extra=carrier_itemlist(anchor, unl[:10], 'top10', '알뜰폰 무제한(QoS) 최저가'), date=GEN_DATE)

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">무제한 요금제 최저가</span>',
        '무제한 요금제 · QoS 속도별 최저가',
        '알뜰폰 무제한 요금제 최저가 비교 — 1·3·5·10Mbps',
        f'데이터를 다 써도 속도 제한으로 계속 쓰는 알뜰폰 무제한(QoS) 요금제 {len(unl):,}개를 1Mbps·3Mbps·5Mbps·10Mbps 속도별로 정리했습니다. '
        f'속도별 최저가와 평생할인·기간할인을 나눠 비교하세요.',
        f'무제한(QoS 포함) {len(unl):,}개 · {DATADATE} 기준',
        f'<a class="maincta" href="../../unlimited/" data-ap-clk="guide">데이터 무제한 전체 보기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">무제한(QoS 포함)</div><div class="tv">{len(unl):,}개</div><div class="ts">최저 월 {won(best[10])}원~</div></div>
      <div class="tile"><div class="tl">1·3·5·10Mbps</div><div class="tv">{len(by["1Mbps"]) + len(by["3Mbps"]) + len(by["5Mbps"]) + len(by["10Mbps"]):,}개</div><div class="ts">1M {len(by["1Mbps"]):,} · 3M {len(by["3Mbps"]):,} · 5M {len(by["5Mbps"]):,} · 10M {len(by["10Mbps"]):,}</div></div>
      <div class="tile"><div class="tl">평생할인 무제한</div><div class="tv">{n_life:,}개</div><div class="ts">{("최저 월 " + won(life_best[10]) + "원~") if life_best else "—"}</div></div>
      <div class="tile"><div class="tl">0원 무제한</div><div class="tv">{n_zero:,}개</div><div class="ts">조건·할인 기간 확인</div></div>
    </div>
  </section>

  <section class="intro" aria-label="무제한 요금제란">
    <p><b>알뜰폰 데이터 무제한 요금제</b>는 크게 두 가지입니다. 하나는 기본 제공 데이터를 다 쓰면 정해진 속도(1·3·5·10Mbps 등)로 계속 쓸 수 있는 <b>QoS 무제한</b>, 다른 하나는 속도 제한 없이 데이터 자체가 무제한인 <b>완전 무제한</b>입니다. 수집 요금제 {len(ROWS):,}개 중 QoS 무제한이 {len(unl) - len(full):,}개, 완전 무제한이 {len(full):,}개입니다.</p>
    <p><b>속도 체감 기준</b> — 1Mbps는 카카오톡·지도·음악·저화질 영상에 충분, 3Mbps는 480p 수준, 5Mbps는 720p 수준, 10Mbps는 1080p 수준 영상까지 무난합니다. 실제 체감은 기기·위치·시간대에 따라 달라집니다. 요금은 속도가 높을수록 비싸므로, 평소 쓰는 용도에 맞는 속도를 고르는 것이 핵심입니다.</p>
  </section>

  <section id="summary-table"><h2 class="sec-h2">속도별 무제한 요금제 최저가 · 평생 vs 기간할인</h2>
    <p class="note">속도(QoS)별로 현재 월 요금이 가장 낮은 요금제와, 평생할인·기간할인 요금제 수 및 각각의 최저 월 요금을 나눠 정리했습니다. ‘현재 월 요금’은 통신사 표시 할인가(페이백 미반영)입니다.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>속도</th><th>요금제 수</th><th>최저 월 요금</th><th>평생할인</th><th>기간할인</th><th>전체</th></tr></thead>
    <tbody>{''.join(t1)}</tbody></table></div>
    <p class="note">그 밖의 속도(3Kbps 등 {len(QOS_ETC):,}개)는 해당 속도 전용 랜딩 페이지가 없어 ‘무제한 전체 보기’에서 확인합니다.</p>
  </section>

  <section id="life-vs-promo"><h2 class="sec-h2">속도별 평생할인 vs 기간할인 12·24개월 총액 비교</h2>
    <p class="note">각 속도에서 평생할인 요금제와 기간할인 요금제 중 현재 월 요금이 가장 낮은 요금제를 하나씩 골라 총액을 계산했습니다. 총액은 할인 기간은 현재 월 요금, 할인 종료 후는 정가로 합산하고 확인된 유심비(1회)를 더한 값입니다.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>구분</th><th>요금제</th><th>현재 월 요금</th><th>할인 종료 후</th><th>12개월 총액</th><th>24개월 총액</th></tr></thead>
    <tbody>{''.join(t2)}</tbody></table></div>
  </section>

  {''.join(secs)}

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>가입 전 꼭 확인하세요</h3>
      <p class="small">QoS(속도 제한) 무제한은 기본 제공 데이터를 다 쓴 뒤 적용되며, 요금제마다 기본 제공량·테더링 한도·통화 조건이 다릅니다. ‘현재 월 요금’은 통신사 표시 할인가(페이백 미반영)이고, 기간할인 요금제는 할인 종료 후 정가로 오릅니다. 데이터 기준일 {DATADATE}.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# ---------- 신규 가이드 7: /guide/budget-under-10k/ ----------
def build_guide_under10k():
    gslug = 'guide/budget-under-10k'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    u10 = sorted([r for r in ROWS if r[10] <= 10000], key=g.sortkey)
    n_life = len([r for r in u10 if g.is_life(r)])
    n_zero = len([r for r in u10 if r[10] == 0])
    n_car = len({r[0] for r in u10})
    best = u10[0]
    best_nz = next(r for r in u10 if r[10] > 0)

    price_buckets = [
        ('0원', 0, 0),
        ('1~1,000원', 1, 1000),
        ('1,001~3,000원', 1001, 3000),
        ('3,001~5,000원', 3001, 5000),
        ('5,001~10,000원', 5001, 10000),
    ]
    t1 = []
    for label, lo, hi in price_buckets:
        rs = sorted([r for r in ROWS if lo <= r[10] <= hi], key=g.sortkey)
        if not rs:
            continue
        b = rs[0]
        t1.append(f'<tr><th>{label}</th><td>{len(rs):,}개</td><td>월 {won(b[10])}원</td><td>{plan_cell(b, 30)}</td></tr>')

    data_buckets = [
        ('데이터 없음 (0GB)', lambda r: r[5] == 0, None, None),
        ('1GB 이상', lambda r: r[5] >= 1, None, None),
        ('5GB 이상', lambda r: r[5] >= 5, '5gb', '5GB 이상 전체'),
        ('10GB 이상', lambda r: r[5] >= 10, '10gb', '10GB 이상 전체'),
        ('15GB 이상', lambda r: r[5] >= 15, '15gb', '15GB 이상 전체'),
        ('50GB 이상', lambda r: r[5] >= 50, None, None),
        ('100GB 이상', lambda r: r[5] >= 100, '100gb', '100GB 이상 전체'),
    ]
    t2 = []
    for label, fn, slug, slabel in data_buckets:
        rs = sorted([r for r in u10 if fn(r)], key=g.sortkey)
        if not rs:
            continue
        b = rs[0]
        link = f'<a href="../../{slug}/">{slabel} →</a>' if slug else '—'
        t2.append(
            f'<tr><th>{label}</th><td>{len(rs):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
            f'<td>{won(g.total_for(b, 12))}원</td><td>{won(g.total_for(b, 24))}원</td><td>{link}</td></tr>')

    top = u10[:10]
    cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(top))
    big = sorted([r for r in u10 if r[5] >= 100], key=g.sortkey)[:5]
    big_cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(big))
    life_rows = sorted([r for r in u10 if g.is_life(r)], key=g.sortkey)
    life_best = life_rows[0] if life_rows else None

    qa = [
        ('월 1만 원 이하 알뜰폰 요금제는 몇 개인가요?',
         f'{DATADATE} 기준 수집 요금제 {len(ROWS):,}개 중 현재 월 요금이 1만 원 이하인 요금제는 {len(u10):,}개(통신사 {n_car}개사)입니다. '
         f'이 중 0원 요금제가 {n_zero:,}개, 평생할인 요금제가 {n_life:,}개이고, 0원을 제외한 최저가는 월 {won(best_nz[10])}원입니다.'),
        ('1만 원 이하 중 100GB 이상 대용량 요금제도 있나요?',
         f'있습니다. 월 1만 원 이하이면서 데이터 100GB 이상인 요금제는 {len([r for r in u10 if r[5] >= 100]):,}개이며, '
         f'현재 월 최저가는 {CARRIERS[big[0][0] if big else 0]} {big[0][3] if big else ""} 월 {won(big[0][10]) if big else 0}원입니다. '
         f'다만 기간할인 요금제는 할인 종료 후 정가로 오르므로 ‘12개월 총액’과 ‘할인 후 정가’를 함께 확인하세요.'),
        ('1만 원 이하 평생요금제 최저가는?',
         (f'월 1만 원 이하 평생할인 요금제는 {n_life:,}개이고, 가장 싼 요금제는 {CARRIERS[life_best[0]]} {life_best[3]} 월 {won(life_best[10])}원입니다. '
          f'평생할인은 할인 기간이 없어 같은 월 요금이 유지되는 표기 기준의 요금제입니다.' if life_best else '수집 데이터에는 없습니다.')),
        ('가장 싼 1만 원 이하 요금제는?',
         f'현재 월 요금이 가장 낮은 요금제는 {CARRIERS[best[0]]} {best[3]}({best[4]}) 월 {won(best[10])}원입니다. '
         f'0원·초저가 요금제는 할인 기간·조건·유심비가 요금제마다 다르므로 신청 전 공식 페이지에서 확인하세요.'),
        ('현재 월 요금과 12·24개월 총액은 어떻게 다른가요?',
         '현재 월 요금은 통신사가 표시한 할인가(페이백 미반영)입니다. 기간할인 요금제는 할인 기간이 끝나면 정가로 오르므로, '
         '12·24개월 총액(할인 기간은 현재 월 요금, 이후는 정가 + 확인된 유심비 1회)으로 비교해야 실제 부담을 알 수 있습니다.'),
    ]
    title = '월 1만 원 이하 알뜰폰 요금제 최저가 비교 — 0원·5GB·15GB·100GB | 알뜰픽'
    desc = (f'월 1만 원 이하 알뜰폰 요금제 {len(u10):,}개({n_car}개사)를 가격대·데이터 구간별로 정리. '
            f'{DATADATE} 기준 최저 {won(best[10])}원부터 5GB·15GB·100GB 이상과 평생할인까지 12·24개월 총액으로 비교합니다.')
    keywords = ('1만원 이하 알뜰폰, 알뜰폰 1만원 이하, 저렴한 알뜰폰 요금제, 알뜰폰 0원, 알뜰폰 5GB, 알뜰폰 100GB 저렴, '
                '알뜰폰 최저가, 알뜰요금제, 알뜰픽')
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': '월 1만 원 이하 알뜰폰', 'item': anchor},
    ], qa, kind='WebPage', extra=carrier_itemlist(anchor, top, 'top10', '월 1만 원 이하 알뜰폰 최저가'), date=GEN_DATE)

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">월 1만 원 이하</span>',
        '1만 원 이하 · 알뜰폰 최저가',
        '월 1만 원 이하 알뜰폰 요금제 최저가 비교',
        f'현재 월 요금이 1만 원 이하인 알뜰폰 요금제 {len(u10):,}개를 가격대와 데이터 구간별로 정리했습니다. '
        f'0원·초저가부터 1만 원 이하 100GB 이상 대용량까지 12·24개월 총액으로 비교하세요.',
        f'1만 원 이하 {len(u10):,}개 · {n_car}개사 · {DATADATE} 기준',
        f'<a class="maincta" href="../../" data-ap-clk="guide">알뜰픽 메인 앱에서 내 조건으로 찾기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">월 1만 원 이하</div><div class="tv">{len(u10):,}개</div><div class="ts">{n_car}개사 · 최저 {won(best[10])}원~</div></div>
      <div class="tile"><div class="tl">5GB 이상</div><div class="tv">{len([r for r in u10 if r[5] >= 5]):,}개</div><div class="ts">최저 {won(sorted([r for r in u10 if r[5] >= 5], key=g.sortkey)[0][10])}원~</div></div>
      <div class="tile"><div class="tl">15GB 이상</div><div class="tv">{len([r for r in u10 if r[5] >= 15]):,}개</div><div class="ts">최저 {won(sorted([r for r in u10 if r[5] >= 15], key=g.sortkey)[0][10])}원~</div></div>
      <div class="tile"><div class="tl">100GB 이상</div><div class="tv">{len([r for r in u10 if r[5] >= 100]):,}개</div><div class="ts">최저 {won(big[0][10]) if big else 0}원~</div></div>
    </div>
  </section>

  <section class="intro" aria-label="1만 원 이하 요금제 고르기">
    <p><b>월 1만 원 이하 알뜰폰 요금제</b>는 {len(u10):,}개로 전체 수집 요금제의 약 {pct(len(u10), len(ROWS))}%를 차지합니다. 0원 요금제 {n_zero:,}개, 1,000원 이하 {len([r for r in ROWS if 1 <= r[10] <= 1000]):,}개처럼 초저가 구간이 넓고, 1만 원 이하에서도 100GB 이상 대용량 요금제가 {len([r for r in u10 if r[5] >= 100]):,}개 있습니다.</p>
    <p><b>비교 기준</b> — ‘현재 월 요금’은 통신사 표시 할인가(페이백 미반영)이고, 기간할인 요금제는 할인 기간이 끝나면 정가로 오릅니다. ‘12·24개월 총액’은 할인 기간은 현재 월 요금, 할인 종료 후는 정가로 합산하고 확인된 유심비(1회)를 더한 값이므로, 표의 총액과 정가를 함께 확인하세요.</p>
  </section>

  <section id="price-table"><h2 class="sec-h2">가격대별 요금제 수와 최저가</h2>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>가격대</th><th>요금제 수</th><th>최저 월 요금</th><th>최저가 요금제</th></tr></thead>
    <tbody>{''.join(t1)}</tbody></table></div>
  </section>

  <section id="data-table"><h2 class="sec-h2">1만 원 이하 데이터 구간별 최저가</h2>
    <p class="note">월 1만 원 이하 요금제 {len(u10):,}개를 데이터 구간별로 나눠 현재 월 요금이 가장 낮은 요금제를 골랐습니다. 같은 가격이면 데이터가 많은 순서입니다.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>데이터 구간</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th><th>24개월 총액</th><th>전체</th></tr></thead>
    <tbody>{''.join(t2)}</tbody></table></div>
  </section>

  <section id="top-under10k"><h2 class="sec-h2">월 1만 원 이하 알뜰폰 최저가 TOP {len(top)}</h2>
    <p class="note">월 1만 원 이하 요금제 {len(u10):,}개 중 현재 월 요금이 낮은 순서로 {len(top)}개입니다. 같은 가격이면 데이터가 많은 순서이고, 평생할인 {n_life:,}개는 카드의 ‘평생할인’ 태그로 구분됩니다.</p>
    <div class="plist" role="list" aria-label="월 1만 원 이하 알뜰폰 최저가">{cards}</div>
  </section>

  <section id="top-under10k-100gb"><h2 class="sec-h2">월 1만 원 이하 · 100GB 이상 최저가 TOP {len(big)}</h2>
    <p class="note">1만 원 이하에서 고용량을 찾는다면 이 5개를 먼저 보세요. 할인 종료 후 정가가 오르는 기간할인 요금제가 많으므로 12·24개월 총액을 꼭 확인하세요. 전체 {len([r for r in u10 if r[5] >= 100]):,}개는 <a href="../../100gb/">100GB 이상 전체 보기 →</a>에서 확인할 수 있습니다.</p>
    <div class="plist" role="list" aria-label="월 1만 원 이하 100GB 이상 최저가">{big_cards}</div>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>가입 전 꼭 확인하세요</h3>
      <p class="small">1만 원 이하 요금제에는 기간할인(할인 종료 후 정가 인상)과 0원·초저가 프로모션이 많습니다. ‘현재 월 요금’은 표시 할인가(페이백 미반영)이고, 유심·eSIM 비용과 약정·조건은 요금제마다 다릅니다. 데이터 기준일 {DATADATE}.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# ---------- 신규 가이드 8: /guide/phone-plus-mvno/ ----------
def build_guide_phone():
    gslug = 'guide/phone-plus-mvno'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    phones = load_phone_gear()
    assert len(phones) == 21, len(phones)
    for p in phones:
        p['pmin'] = phone_price_min(p['price'])
        assert p['pmin'] > 0, p
    PHONE_ASOF = '2026-12-22'

    def cheapest(rows):
        return sorted(rows, key=g.sortkey)[0]

    c_life1m = cheapest([r for r in speed_rows('1Mbps') if g.is_life(r)])
    c_15 = cheapest([r for r in ROWS if r[5] >= 15])
    c_100 = cheapest([r for r in ROWS if r[5] >= 100])
    c_10m = cheapest(speed_rows('10Mbps'))
    combos = [
        ('무제한 1Mbps 평생', c_life1m),
        ('15GB 이상', c_15),
        ('100GB 이상', c_100),
        ('10Mbps 무제한', c_10m),
    ]

    combo_rows = []
    for label, r in combos:
        t24 = g.total_for(r, 24)
        badge, detail, kind = g.disc(r)
        combo_rows.append(
            f'<tr><th>{esc(label)}</th><td>{plan_cell(r, 30)}</td><td>월 {won(r[10])}원</td>'
            f'<td>{esc(detail)}</td><td>{won(t24)}원</td></tr>')

    head_cols = ''.join(f'<th>{esc(label)}</th>' for label, _ in combos)
    t_rows = []
    for p in phones:
        cells = []
        for _, r in combos:
            tot = p['pmin'] + g.total_for(r, 24)
            cells.append(f'<td>약 {won(tot)}원</td>')
        pname = (f'<a href="{esc(p["url"])}" target="_blank" rel="noopener noreferrer nofollow sponsored" '
                 f'referrerpolicy="no-referrer" data-ap-clk="coupang">{esc(p["name"])}</a>')
        t_rows.append(
            f'<tr><th>{pname}<br><span class="small">{esc(p["cap"])} · {esc(p["tag"])}</span></th>'
            f'<td>{esc(p["price"])}</td>{"".join(cells)}</tr>')

    # 참고가 낮은 순 목록
    by_price = sorted(phones, key=lambda p: (p['pmin'], p['name']))
    price_rows = ''.join(
        f'<tr><th><a href="{esc(p["url"])}" target="_blank" rel="noopener noreferrer nofollow sponsored" '
        f'referrerpolicy="no-referrer" data-ap-clk="coupang">{esc(p["name"])}</a></th><td>{esc(p["cap"])}</td>'
        f'<td>{esc(p["release"])}</td><td>{esc(p["tag"])}</td><td>{esc(p["price"])}</td></tr>'
        for p in by_price)

    cheap_p = by_price[0]
    mid_p = by_price[len(by_price) // 2]
    top_p = by_price[-1]
    ex1 = cheap_p['pmin'] + g.total_for(c_life1m, 24)
    ex2 = mid_p['pmin'] + g.total_for(c_15, 24)
    ex3 = top_p['pmin'] + g.total_for(c_10m, 24)

    esim_only = phone_esim_only()

    qa = [
        ('자급제폰 + 알뜰폰 조합이 유리한가요?',
         '자급제폰은 통신사 약정 없이 기기를 할인 없이(또는 카드·프로모션가로) 사고, 알뜰폰 요금제는 약정 없이 월 요금만 내는 구조입니다. '
         '약정 할인 대신 기기값을 한 번에 부담하지만, 알뜰폰 요금이 저렴해 24개월 총액이 통신사 약정 조합보다 낮아지는 경우가 많습니다. '
         '실제 총액은 기기 가격·요금제 할인 기간·유심·eSIM 비용에 따라 달라지므로 이 페이지의 24개월 총액 표로 비교하세요.'),
        ('24개월 총액은 어떻게 계산했나요?',
         f'자급제폰 참고가({PHONE_ASOF} 공개 비교 기준 참고가)의 최저값 + 알뜰폰 요금제의 24개월 총액입니다. '
         f'요금제 24개월 총액은 할인 기간은 현재 월 요금, 할인 종료 후는 정가로 합산하고 확인된 유심비(1회)를 더한 값입니다. '
         f'기기 할부·이자·배송비·부속품은 포함하지 않았습니다.'),
        ('자급제폰 가격은 언제 기준인가요?',
         f'이 페이지의 자급제폰 {len(phones)}종 참고가는 {PHONE_ASOF} 공개 비교 기준 참고가이며, 옵션·할인·재고에 따라 실제 결제 금액과 다를 수 있습니다. '
         f'기종 이름을 누르면 쿠팡에서 해당 기종을 검색할 수 있으며, 최종 가격은 쿠팡 판매처 표기가 기준입니다.'),
        ('자급제폰과 알뜰폰은 어떤 조합이 좋나요?',
         f'가성비는 {cheap_p["name"]}({cheap_p["price"]}) + 무제한 1Mbps 평생 조합(24개월 약 {won(ex1)}원), '
         f'균형은 {mid_p["name"]} + 15GB 이상 조합(약 {won(ex2)}원), 고용량·고화질은 {top_p["name"]} + 10Mbps 무제한 조합(약 {won(ex3)}원)을 예시로 볼 수 있습니다. '
         f'데이터 사용량이 적으면 저가 요금제, 영상·게임이 많으면 속도·용량이 높은 요금제가 유리합니다.'),
        ('eSIM으로도 개통할 수 있나요?',
         (f'기기에 따라 다릅니다. 자급제폰 {len(phones)}종 스펙에서 ‘eSIM 전용’으로 표기된 기종은 '
          + ', '.join(esim_only) + f' {len(esim_only)}종입니다. 나머지 기종의 eSIM 지원 여부는 제조사 공식 스펙을 확인하세요. '
          f'eSIM 표기 요금제 {len(ESIM_ROWS):,}개는 알뜰폰 가이드의 ‘eSIM·듀얼심’ 페이지에서 볼 수 있습니다.'
          if esim_only else
          '기기에 따라 다르므로 제조사 공식 스펙과 통신사 안내를 확인하세요.')),
    ]
    title = '자급제폰 + 알뜰폰 조합 추천 — 21종 24개월 총액 비교 | 알뜰픽'
    desc = (f'자급제폰 {len(phones)}종 참고가와 알뜰폰 요금제 4개 조합의 24개월 총액을 비교표로 정리. '
            f'{DATADATE} 기준 무제한 1Mbps·15GB·100GB·10Mbps 조합별 총액과 가성비 조합을 한눈에 확인하세요.')
    keywords = ('자급제폰 알뜰폰 조합, 자급제폰 요금제 추천, 자급제 알뜰폰, 자급제폰 24개월 총액, 자급제폰 시세, '
                '아이폰 자급제 요금제, 갤럭시 자급제 요금제, 알뜰폰 추천, 알뜰픽')

    ld_phones = {
        '@type': 'ItemList', '@id': f'{anchor}#phones', 'name': f'자급제폰 {len(phones)}종 참고가 · {PHONE_ASOF} 기준',
        'numberOfItems': len(phones),
        'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'name': f'{p["name"]} {p["cap"]}', 'url': p['url'],
             'description': f'{p["tag"]} · {p["release"]} · 참고가 {p["price"]} · 24개월 총액 약 {won(p["pmin"] + g.total_for(c_life1m, 24))}원(무제한 1Mbps 평생 조합)'}
            for i, p in enumerate(phones)
        ],
    }
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': '자급제폰 + 알뜰폰 조합', 'item': anchor},
    ], qa, kind='WebPage', extra=ld_phones, date=GEN_DATE)

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">자급제폰 + 알뜰폰 조합</span>',
        '자급제폰 + 알뜰폰 · 24개월 총액 비교',
        '자급제폰 + 알뜰폰 조합 추천 — 24개월 총액 비교',
        f'자급제폰 {len(phones)}종 참고가에 실제 알뜰폰 요금제 4개 조합의 24개월 총액을 더해 기종별로 비교했습니다. '
        f'자급제폰을 사면서 알뜰폰으로 바꿀 때 총액이 얼마인지 한눈에 확인하세요.',
        f'자급제폰 {len(phones)}종 · 요금제 조합 4종 · 참고가 {PHONE_ASOF} · 요금 데이터 {DATADATE}',
        f'<a class="maincta" href="../../#phones" data-ap-clk="guide">자급제폰 시세·스펙 비교 보기 →</a>', prefix)

    combo_cards = ''.join(g.card_html(r, i + 1, {}) for i, (_, r) in enumerate(combos))
    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">자급제폰</div><div class="tv">{len(phones)}종</div><div class="ts">{esc(cheap_p["price"])}</div></div>
      <div class="tile"><div class="tl">요금제 조합</div><div class="tv">4종</div><div class="ts">1Mbps 평생~10Mbps</div></div>
      <div class="tile"><div class="tl">최저 24개월 총액</div><div class="tv">약 {won(ex1)}원</div><div class="ts">{esc(cheap_p["name"])} + 무제한 1Mbps 평생</div></div>
      <div class="tile"><div class="tl">요금 데이터</div><div class="tv">{DATADATE}</div><div class="ts">기기 참고가 {PHONE_ASOF}</div></div>
    </div>
  </section>

  <section class="intro" aria-label="자급제폰 + 알뜰폰 구조">
    <p><b>자급제폰 + 알뜰폰</b>은 기기를 통신사 약정 없이 자급제로 사고, 알뜰폰 요금제를 약정 없이 쓰는 조합입니다. 기기값을 나눠 내는 대신 알뜰폰 월 요금이 저렴해, 24개월로 합치면 총액이 낮아지는 경우가 많습니다. 이 페이지는 알뜰픽의 자급제폰 {len(phones)}종 참고가와 실제 수집 요금제({len(ROWS):,}개·{len(CARRIERS)}개사)로 24개월 총액을 계산했습니다.</p>
    <p><b>계산 방식</b> — 24개월 총액 = 자급제폰 참고가(최저값) + 요금제 24개월 총액(할인 기간은 현재 월 요금, 할인 종료 후는 정가, 확인된 유심비 1회 포함). 기기 할부 이자·배송비·부속품은 포함하지 않았습니다.</p>
  </section>

  <section id="combo-plans"><h2 class="sec-h2">비교에 쓴 알뜰폰 요금제 4개 조합</h2>
    <p class="note">각 조건에서 {DATADATE} 기준 현재 월 요금이 가장 낮은 실제 요금제입니다. ‘24개월 총액’은 요금제만의 총액(기기값 제외)입니다.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>조합</th><th>요금제</th><th>현재 월 요금</th><th>할인 종료 후</th><th>요금제 24개월 총액</th></tr></thead>
    <tbody>{''.join(combo_rows)}</tbody></table></div>
    <div class="plist" role="list" aria-label="비교 조합 요금제" style="margin-top:12px">{combo_cards}</div>
  </section>

  <section id="total-table"><h2 class="sec-h2">자급제폰 {len(phones)}종 × 요금제 조합 24개월 총액 비교</h2>
    <p class="note">기종 이름을 누르면 쿠팡에서 해당 기종 검색으로 이동합니다. 표의 금액은 ‘기기 참고가 + 요금제 24개월 총액’이며, 기기 참고가는 {PHONE_ASOF} 공개 비교 기준 참고가입니다. 옵션·할인에 따라 실제 결제 금액과 다를 수 있습니다.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>기종</th><th>참고가</th>{head_cols}</tr></thead>
    <tbody>{''.join(t_rows)}</tbody></table></div>
    <p class="note small">이 페이지의 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. 상품 가격·재고·구성은 쿠팡 판매처 표기가 최종 기준입니다.</p>
  </section>

  <section id="combo-examples"><h2 class="sec-h2">상황별 추천 조합 예시</h2>
    <div class="box">
      <p><b>가성비·입문·효도폰</b> — {esc(cheap_p["name"])}({esc(cheap_p["price"])}) + {plan_cell(c_life1m, 28)}(월 {won(c_life1m[10])}원) 조합. 24개월 총액 약 {won(ex1)}원. 전화·카카오톡·지도 중심이면 1Mbps 평생 무제한으로 충분합니다.</p>
      <p><b>균형형</b> — {esc(mid_p["name"])}({esc(mid_p["price"])}) + {plan_cell(c_15, 28)} 조합. 24개월 총액 약 {won(ex2)}원. 데이터 15GB 이상으로 영상·SNS를 무난하게 씁니다.</p>
      <p><b>고용량·고화질</b> — {esc(top_p["name"])}({esc(top_p["price"])}) + {plan_cell(c_10m, 28)} 조합. 24개월 총액 약 {won(ex3)}원. 10Mbps QoS 무제한으로 화질 높은 영상도 쾌적합니다.</p>
      <p class="small">조합마다 가장 저렴한 요금제를 자동으로 골랐으므로, 통화량·데이터 사용량이 다르면 다른 요금제가 유리할 수 있습니다. 알뜰픽 메인 앱에서 조건별로 비교하세요.</p>
    </div>
  </section>

  <section id="phone-list"><h2 class="sec-h2">자급제폰 {len(phones)}종 참고가 낮은 순</h2>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>기종</th><th>용량</th><th>출시</th><th>태그</th><th>참고가</th></tr></thead>
    <tbody>{price_rows}</tbody></table></div>
    <p class="note">표시가는 {PHONE_ASOF} 공개 비교 기준 참고가이며, 옵션·할인에 따라 실제 결제 금액과 다를 수 있습니다. 스펙(화면·칩셋·배터리) 비교는 <a href="../../#phones">알뜰픽 메인 앱 자급제폰 섹션</a>에서 확인하세요.</p>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>가입 전 꼭 확인하세요</h3>
      <p class="small">이 페이지의 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. 자급제폰 참고가는 {PHONE_ASOF} 공개 비교 기준 참고가이며 실제 결제 금액과 다를 수 있습니다. 요금제 24개월 총액은 할인 종료 후 정가와 확인된 유심비(1회)를 포함하며, 기기 할부 이자·배송비·부속품은 제외했습니다. 요금 데이터 기준일 {DATADATE}.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# ---------- 신규 가이드 9: /guide/dual-sim/ ----------
def build_guide_dualsim():
    gslug = 'guide/dual-sim'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    es = sorted(ESIM_ROWS, key=g.sortkey)
    n_es = len(es)
    n_car = len({r[0] for r in es})
    best = es[0]
    n_life = len([r for r in es if g.is_life(r)])
    n_usimfree = len([r for r in es if (r[23] & 8) or r[19] == 0])
    esim_only = phone_esim_only()

    buckets = [
        ('1GB 이상', lambda r: r[5] >= 1, None),
        ('5GB 이상', lambda r: r[5] >= 5, '5gb'),
        ('10GB 이상', lambda r: r[5] >= 10, '10gb'),
        ('15GB 이상', lambda r: r[5] >= 15, '15gb'),
        ('50GB 이상', lambda r: r[5] >= 50, None),
        ('100GB 이상', lambda r: r[5] >= 100, '100gb'),
    ]
    t1 = []
    for label, fn, slug in buckets:
        rs = sorted([r for r in es if fn(r)], key=g.sortkey)
        if not rs:
            continue
        b = rs[0]
        link = f'<a href="../../{slug}/">{label} 전체 →</a>' if slug else '—'
        t1.append(f'<tr><th>{label}</th><td>{len(rs):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 26)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td><td>{won(g.total_for(b, 24))}원</td><td>{link}</td></tr>')

    t2 = []
    for ci in sorted({r[0] for r in es}, key=lambda c: CARRIERS[c]):
        rs = sorted([r for r in es if r[0] == ci], key=g.sortkey)
        b = rs[0]
        t2.append(f'<tr><th>{esc(CARRIERS[ci])}</th><td>{len(rs):,}개</td><td>월 {won(b[10])}원</td><td>{plan_link_or_text(b, 30)}</td></tr>')

    top = es[:10]
    cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(top))

    qa = [
        ('알뜰폰 eSIM 요금제는 몇 개인가요?',
         f'{DATADATE} 기준 요금제명에 eSIM이 표기된 알뜰폰 요금제는 {n_es:,}개({n_car}개사)이며, 현재 월 최저 요금은 {won(best[10])}원입니다. '
         f'이 중 유심·eSIM 무료 혜택이 있는 요금제는 {n_usimfree:,}개입니다. 수집 데이터에서 eSIM 표기 요금제는 모두 LG U+망 요금제입니다.'),
        ('eSIM과 듀얼심은 어떻게 다른가요?',
         'eSIM은 유심 칩 없이 기기에 내려받는 디지털 유심입니다. 듀얼심은 물리 유심 1개와 eSIM 1개(또는 eSIM 2개)를 동시에 켜 두고 두 번호를 쓰는 방식입니다. '
         '알뜰폰 eSIM은 기존 번호(통화·문자)는 그대로 두고 데이터·업무용 번호를 알뜰폰으로 추가하는 조합에 많이 씁니다.'),
        ('eSIM 개통은 어떻게 하나요?',
         '요금제를 신청할 때 개통 방식에서 eSIM을 선택하고, 통신사 안내에 따라 QR코드 또는 앱으로 프로파일을 내려받습니다. '
         'eSIM 다운로드 비용은 통신사·요금제에 따라 무료이거나 1회 요금(예: 2,750원)이 붙습니다. 세부 절차는 알뜰폰 가이드의 ‘셀프개통 체크리스트’ 페이지에서 확인하세요.'),
        ('어떤 자급제폰이 eSIM을 지원하나요?',
         (f'알뜰픽 자급제폰 21종 스펙에서 ‘eSIM 전용’으로 표기된 기종은 ' + ', '.join(esim_only) + f' {len(esim_only)}종입니다. '
          f'그 밖의 기종은 물리 유심과 eSIM을 함께 쓰는 경우가 많지만, 지원 여부는 제조사 공식 스펙에서 확인하세요.'
          if esim_only else '기종별 제조사 공식 스펙에서 eSIM 지원 여부를 확인하세요.')),
        ('eSIM 요금제 중 가장 싼 것은?',
         f'{DATADATE} 기준 eSIM 표기 요금제 중 현재 월 요금이 가장 낮은 것은 {CARRIERS[best[0]]} {best[3]}({best[4]}) 월 {won(best[10])}원입니다. '
         + (f'eSIM 표기 요금제 중 평생할인은 {n_life:,}개입니다.' if n_life else 'eSIM 표기 요금제 중 평생할인 표기 요금제는 수집 데이터에 없습니다.')),
    ]
    title = '알뜰폰 eSIM·듀얼심 요금제 비교 — eSIM 무료 요금제 최저가 | 알뜰픽'
    desc = (f'알뜰폰 eSIM 표기 요금제 {n_es:,}개({n_car}개사)를 구간·통신사별로 비교. '
            f'{DATADATE} 기준 최저 월 {won(best[10])}원부터 eSIM 무료·듀얼심 개통 방법까지 정리했습니다.')
    keywords = ('eSIM 알뜰폰, eSIM 요금제, 알뜰폰 eSIM 무료, 듀얼심 알뜰폰, eSIM 듀얼심, 알뜰폰 eSIM 개통, '
                'esim 추천, 알뜰폰 최저가, 알뜰픽')
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': 'eSIM·듀얼심 요금제', 'item': anchor},
    ], qa, kind='WebPage', extra=carrier_itemlist(anchor, top, 'top10', 'eSIM 표기 알뜰폰 최저가'), date=GEN_DATE)

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">eSIM·듀얼심</span>',
        'eSIM·듀얼심 · 알뜰폰 요금제 비교',
        '알뜰폰 eSIM·듀얼심 요금제 비교',
        f'요금제명에 eSIM이 표기된 알뜰폰 요금제 {n_es:,}개를 데이터 구간·통신사별로 정리했습니다. '
        f'물리 유심과 eSIM을 함께 쓰는 듀얼심 구성과 eSIM 무료 혜택, 개통 시 확인사항도 함께 안내합니다.',
        f'eSIM 표기 {n_es:,}개 · {n_car}개사 · {DATADATE} 기준',
        f'<a class="maincta" href="../../esim/" data-ap-clk="guide">eSIM 알뜰폰 전체 보기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">eSIM 표기 요금제</div><div class="tv">{n_es:,}개</div><div class="ts">{n_car}개사 · 최저 {won(best[10])}원~</div></div>
      <div class="tile"><div class="tl">eSIM + 유심 무료</div><div class="tv">{n_usimfree:,}개</div><div class="ts">유심·eSIM 비용 0원 혜택</div></div>
      <div class="tile"><div class="tl">eSIM 표기 통신망</div><div class="tv">LG U+망</div><div class="ts">수집 데이터 기준 {n_es:,}개 전체</div></div>
      <div class="tile"><div class="tl">유심 무료 요금제</div><div class="tv">{len(USIMFREE_ROWS):,}개</div><div class="ts">물리 유심 기준 전체</div></div>
    </div>
  </section>

  <section class="intro" aria-label="eSIM·듀얼심 안내">
    <p><b>eSIM</b>은 유심 칩 없이 기기에 내려받는 디지털 유심입니다. 알뜰폰은 eSIM 개통을 지원하는 요금제·통신사가 늘고 있으며, 알뜰픽 수집 데이터({DATADATE} 기준)에서 요금제명에 eSIM이 표기된 요금제는 {n_es:,}개({n_car}개사)입니다. 이 중 유심·eSIM 무료 혜택이 있는 요금제는 {n_usimfree:,}개{(' · 평생할인 요금제 ' + format(n_life, ',') + '개') if n_life else ''}입니다.</p>
    <p><b>듀얼심</b>은 물리 유심 1개와 eSIM 1개(또는 eSIM 2개)를 동시에 켜 두는 구성입니다. 기존 번호로 통화·문자를 받으면서 알뜰폰 eSIM을 데이터·업무용 회선으로 추가하거나, 국내 요금제 + 저가 통화 회선을 나눠 쓰는 데 적합합니다. 요금제명에 eSIM 표기가 없는 요금제도 eSIM 개통이 가능한 경우가 있으니, 가입 전 통신사 공식 안내에서 확인하세요.</p>
  </section>

  <section id="data-table"><h2 class="sec-h2">eSIM 표기 요금제 데이터 구간별 최저가</h2>
    <p class="note">요금제명에 eSIM이 표기된 {n_es:,}개 요금제를 데이터 구간별로 나눠 현재 월 요금이 가장 낮은 요금제를 골랐습니다. ‘24개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함합니다.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>데이터 구간</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th><th>24개월 총액</th><th>전체</th></tr></thead>
    <tbody>{''.join(t1)}</tbody></table></div>
  </section>

  <section id="carrier-table"><h2 class="sec-h2">eSIM 표기 요금제 통신사별 최저가</h2>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>통신사</th><th>요금제 수</th><th>최저 월 요금</th><th>최저가 요금제</th></tr></thead>
    <tbody>{''.join(t2)}</tbody></table></div>
    <p class="note">통신사별 전체 목록은 <a href="../../carriers/">통신사 45곳 최저가</a>와 <a href="../../esim/">eSIM 알뜰폰 전체 보기</a>에서 확인하세요.</p>
  </section>

  <section id="top-esim"><h2 class="sec-h2">eSIM 표기 알뜰폰 최저가 TOP {len(top)}</h2>
    <p class="note">eSIM 표기 요금제 {n_es:,}개 중 현재 월 요금이 낮은 순서로 {len(top)}개입니다. 같은 가격이면 데이터가 많은 순서입니다.</p>
    <div class="plist" role="list" aria-label="eSIM 표기 알뜰폰 최저가">{cards}</div>
  </section>

  <section id="dual-sim-tips"><h2 class="sec-h2">듀얼심 활용 팁 · 개통 체크리스트</h2>
    <div class="box">
      <p><b>구성 예시 1 · 기존 번호 유지 + 데이터용 eSIM</b> — 기존 통신사 요금제는 그대로 두고, 알뜰폰 eSIM을 데이터용으로 추가합니다. 데이터 사용량이 많지 않으면 월 1만 원 이하 요금제도 후보입니다.</p>
      <p><b>구성 예시 2 · 업무·개인 번호 분리</b> — 개인 번호(물리 유심)와 업무 번호(eSIM)를 한 기기에 두고, 통화·문자·데이터 기본 회선을 설정에서 바꿔 씁니다.</p>
      <p><b>구성 예시 3 · 자급제폰 eSIM 전용 기종</b> — {', '.join(esim_only) if esim_only else 'eSIM 전용 기종'}처럼 물리 유심 슬롯이 없는 기종은 eSIM으로만 개통합니다. 이 경우 eSIM 개통이 가능한 통신사·요금제인지 먼저 확인하세요.</p>
      <p class="small">개통 전 준비물·단계별 절차는 <a href="../self-activation/">셀프개통 체크리스트</a>, 유심·eSIM 무료 요금제는 <a href="../../usim-free/">유심 무료 요금제 전체 보기</a>에서 확인하세요.</p>
    </div>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>가입 전 꼭 확인하세요</h3>
      <p class="small">eSIM 지원 여부·개통 방식·다운로드 비용은 기기와 통신사·요금제에 따라 다릅니다. 요금제명에 eSIM 표기가 없는 요금제도 eSIM 개통이 가능할 수 있으니 가입 전 통신사 공식 안내에서 확인하세요. 데이터 기준일 {DATADATE}.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# ---------- 신규 가이드 10: /guide/senior-plans/ ----------
def build_guide_senior():
    gslug = 'guide/senior-plans'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    vu = sorted([r for r in ROWS if r[9] == 1], key=g.sortkey)
    YOUTH_RE = re.compile(r'청소년|주니어|키즈|어린이|만 ?4세|만 ?12세')
    not_youth = lambda r: not (YOUTH_RE.search(str(r[3])) or YOUTH_RE.search(str(r[14])))
    small = sorted([r for r in ROWS if r[9] == 1 and r[5] <= 1 and not_youth(r)], key=g.sortkey)
    nodata_v = sorted([r for r in ROWS if r[9] == 1 and r[5] == 0 and not_youth(r)], key=g.sortkey)
    best = small[0]
    life_small = sorted([r for r in small if g.is_life(r)], key=g.sortkey)
    n_car = len({r[0] for r in small})

    buckets = [
        ('데이터 없음 (통화만)', lambda r: r[5] == 0),
        ('1GB 이하', lambda r: 0 < r[5] <= 1),
        ('3GB 이하', lambda r: 1 < r[5] <= 3),
        ('5GB 이하', lambda r: 3 < r[5] <= 5),
        ('10GB 이하', lambda r: 5 < r[5] <= 10),
    ]
    t1 = []
    for label, fn in buckets:
        rs = sorted([r for r in ROWS if r[9] == 1 and fn(r) and not_youth(r)], key=g.sortkey)
        if not rs:
            continue
        b = rs[0]
        t1.append(f'<tr><th>{label}</th><td>{len(rs):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 26)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td><td>{won(g.total_for(b, 24))}원</td></tr>')

    top = small[:10]
    cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(top))

    qa = [
        ('어르신·효도폰 요금제는 무엇을 봐야 하나요?',
         '통화가 무제한인지(문자·통화 건수 제한 여부), 데이터가 소량(1GB 이하·300MB 등)으로 충분한지, 월 요금이 평생 유지되는지, 유심·eSIM 비용이 붙는지를 차례로 확인하세요. '
         f'{DATADATE} 기준 음성 통화가 무제한인 알뜰폰 요금제는 {len(vu):,}개이고, 그중 데이터 1GB 이하 요금제는 {len(small):,}개({n_car}개사)입니다.'),
        ('통화 무제한 + 데이터 1GB 이하 최저가는?',
         f'{DATADATE} 기준 통화 무제한·데이터 1GB 이하 요금제 중 현재 월 요금이 가장 낮은 것은 {CARRIERS[best[0]]} {best[3]}({best[4]}) 월 {won(best[10])}원입니다. '
         + (f'평생할인 요금제 최저가는 {CARRIERS[life_small[0][0]]} {life_small[0][3]} 월 {won(life_small[0][10])}원입니다.' if life_small else '')),
        ('데이터 없이 통화만 하는 요금제도 있나요?',
         (f'있습니다. 음성 통화 무제한이면서 데이터가 없는 요금제는 {len(nodata_v):,}개이고 최저 월 {won(nodata_v[0][10])}원입니다. '
          f'다만 데이터가 없으면 지도·카카오톡도 쓸 수 없으므로, 300MB~1GB 소량 데이터가 포함된 요금제({len([r for r in small if r[5] > 0]):,}개)가 실사용에 더 편한 경우가 많습니다.' if nodata_v else '수집 데이터에는 없습니다.')),
        ('효도폰은 기기와 요금제를 어떻게 골라야 하나요?',
         '자급제폰(가성비·효도폰 태그 기종)을 저렴하게 사고 알뜰폰 요금제로 개통하는 조합이 총액이 낮은 편입니다. '
         '기기 가격과 요금제 24개월 총액은 알뜰폰 가이드의 ‘자급제폰 + 알뜰폰 조합’ 페이지에서, 유심·eSIM 개통 절차는 ‘셀프개통 체크리스트’ 페이지에서 확인하세요.'),
        ('월 1만 원 이하 요금제도 어르신에게 맞나요?',
         f'네. 월 1만 원 이하 요금제 중 통화 무제한·데이터 1GB 이하 요금제가 다수 있고, 전화·문자 위주라면 충분합니다. '
         f'1만 원 이하 요금제 전체는 알뜰폰 가이드의 ‘월 1만 원 이하’ 페이지에서 볼 수 있습니다.'),
    ]
    title = '어르신·효도폰 알뜰폰 요금제 — 통화 무제한·소량 데이터 최저가 | 알뜰픽'
    desc = (f'어르신·효도폰용 알뜰폰 요금제를 통화 무제한·소량 데이터 기준으로 정리. '
            f'{DATADATE} 기준 통화 무제한 요금제 {len(vu):,}개, 데이터 1GB 이하 {len(small):,}개 중 최저가를 비교합니다.')
    keywords = ('효도폰 요금제, 어르신 알뜰폰, 어르신 요금제, 부모님 알뜰폰, 통화 무제한 알뜰폰, 소량 데이터 알뜰폰, '
                '효도폰 알뜰폰, 알뜰폰 최저가, 알뜰픽')
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': '어르신·효도폰 요금제', 'item': anchor},
    ], qa, kind='WebPage', extra=carrier_itemlist(anchor, top, 'top10', '통화 무제한·소량 데이터 최저가'), date=GEN_DATE)

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">어르신·효도폰</span>',
        '효도폰·어르신 · 통화 무제한·소량 데이터',
        '어르신·효도폰 알뜰폰 요금제 최저가',
        f'통화가 무제한이면서 데이터는 1GB 이하로 충분한 어르신·효도폰용 알뜰폰 요금제를 모았습니다. '
        f'통화 무제한 요금제 {len(vu):,}개 중 데이터 구간별 최저가와 12·24개월 총액을 비교하세요.',
        f'통화 무제한 {len(vu):,}개 · 데이터 1GB 이하 {len(small):,}개 · {DATADATE} 기준',
        f'<a class="maincta" href="../../unlimited-call/" data-ap-clk="guide">통화 무제한 요금제 전체 보기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">통화 무제한 요금제</div><div class="tv">{len(vu):,}개</div><div class="ts">최저 월 {won(vu[0][10])}원~</div></div>
      <div class="tile"><div class="tl">통화 무제한 · 1GB 이하</div><div class="tv">{len(small):,}개</div><div class="ts">{n_car}개사 · 최저 {won(best[10])}원~</div></div>
      <div class="tile"><div class="tl">데이터 없음 (통화만)</div><div class="tv">{len(nodata_v):,}개</div><div class="ts">최저 {won(nodata_v[0][10]) if nodata_v else 0}원~</div></div>
      <div class="tile"><div class="tl">평생할인 (1GB 이하)</div><div class="tv">{len(life_small):,}개</div><div class="ts">{("최저 월 " + won(life_small[0][10]) + "원~") if life_small else "—"}</div></div>
    </div>
  </section>

  <section class="intro" aria-label="어르신 요금제 고르기">
    <p><b>어르신·효도폰 요금제</b>는 데이터를 많이 쓰지 않고 통화·문자 위주라면 <b>통화 무제한 + 소량 데이터(1GB 이하)</b>가 핵심입니다. 수집 요금제 {len(ROWS):,}개 중 음성 통화가 무제한인 요금제는 {len(vu):,}개, 그중 데이터 1GB 이하 요금제는 {len(small):,}개({n_car}개사)입니다.</p>
    <p><b>고를 때 확인할 것</b> — ① 통화 무제한 여부(문자 건수 제한 확인) ② 데이터가 0GB인지 300MB~1GB인지(지도·카카오톡을 쓰면 소량 데이터가 편함) ③ 할인 기간이 없는 평생할인인지 ④ 유심·eSIM 비용과 개통 방법. 기기는 자급제폰(가성비·효도폰 태그)과 함께 사면 총액이 낮아집니다.</p>
  </section>

  <section id="bucket-table"><h2 class="sec-h2">통화 무제한 · 데이터 구간별 최저가</h2>
    <p class="note">음성 통화가 무제한인 요금제를 데이터 구간별로 나눠 현재 월 요금이 가장 낮은 요금제를 골랐습니다. ‘24개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함합니다.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>데이터 구간</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th><th>24개월 총액</th></tr></thead>
    <tbody>{''.join(t1)}</tbody></table></div>
  </section>

  <section id="top-senior"><h2 class="sec-h2">통화 무제한 · 데이터 1GB 이하 최저가 TOP {len(top)}</h2>
    <p class="note">통화 무제한·데이터 1GB 이하 요금제 {len(small):,}개 중 현재 월 요금이 낮은 순서로 {len(top)}개입니다. 같은 가격이면 데이터가 많은 순서입니다.</p>
    <div class="plist" role="list" aria-label="어르신·효도폰 최저가">{cards}</div>
  </section>

  <section id="senior-checklist"><h2 class="sec-h2">효도폰 준비 체크리스트</h2>
    <div class="box">
      <p><b>1. 요금제</b> — 통화 무제한 + 데이터 1GB 이하 요금제({len(small):,}개) 중 평생할인 우선으로 고릅니다. 데이터 없이 통화만 하는 요금제({len(nodata_v):,}개)는 지도·메신저를 못 쓰므로 주의하세요.</p>
      <p><b>2. 기기</b> — 자급제폰의 ‘가성비·효도폰’ 태그 기종(예: 갤럭시 A16·A17)이 저렴합니다. 기종별 24개월 총액은 <a href="../phone-plus-mvno/">자급제폰 + 알뜰폰 조합 가이드</a>에서 확인하세요.</p>
      <p><b>3. 개통</b> — 유심 또는 eSIM으로 셀프개통합니다. 준비물과 단계는 <a href="../self-activation/">셀프개통 체크리스트</a>에 정리했습니다. eSIM은 <a href="../dual-sim/">eSIM·듀얼심 가이드</a>를 참고하세요.</p>
      <p><b>4. 비용</b> — 유심비·eSIM 다운로드 비용이 무료인지, 할인 종료 후 정가가 오르지 않는지(평생할인) 확인하세요. 전체 통화 무제한 요금제는 <a href="../../unlimited-call/">통화 무제한 전체 보기</a>에서 볼 수 있습니다.</p>
    </div>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>가입 전 꼭 확인하세요</h3>
      <p class="small">‘통화 무제한’은 음성 통화 기준이며 문자 건수·데이터 제공량은 요금제마다 다릅니다. 기간할인 요금제는 할인 종료 후 정가로 오르므로 ‘12·24개월 총액’을 함께 확인하세요. 데이터 기준일 {DATADATE}.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# ---------- 신규 가이드 11: /guide/data-10gb/ ----------
def build_guide_data10():
    gslug = 'guide/data-10gb'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    rs = sorted([r for r in ROWS if 10 <= r[5] <= 15], key=g.sortkey)
    n = len(rs); best = rs[0]; n_car = len({r[0] for r in rs})
    life_rows = sorted([r for r in rs if g.is_life(r)], key=g.sortkey)
    n_life = len(life_rows); life_best = life_rows[0] if life_rows else None
    n_unlim = len([r for r in rs if r[9] == 1]); n_qos = len([r for r in rs if r[6] >= 0])

    bands = [('10GB ~ 11GB', lambda r: 10 <= r[5] < 11), ('11GB ~ 12GB', lambda r: 11 <= r[5] < 12),
             ('12GB ~ 15GB 미만', lambda r: 12 <= r[5] < 15), ('15GB', lambda r: r[5] == 15)]
    t1 = []
    for label, fn in bands:
        br = sorted([r for r in rs if fn(r)], key=g.sortkey)
        if not br:
            continue
        b = br[0]
        t1.append(f'<tr><th>{label}</th><td>{len(br):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td><td>{won(g.total_for(b, 24))}원</td></tr>')
    conds = [('통화 무제한', lambda r: r[9] == 1), ('통화 분 제공(제한)', lambda r: r[9] != 1),
             ('QoS 있음(소진 후 속도 제한)', lambda r: r[6] >= 0), ('QoS 없음(소진 후 과금·차단)', lambda r: r[6] < 0),
             ('평생할인', g.is_life),
             ('기간할인', lambda r: (not g.is_life(r)) and r[11] not in (-1, 0) and r[12] > r[10])]
    t2 = []
    for label, fn in conds:
        br = sorted([r for r in rs if fn(r)], key=g.sortkey)
        if not br:
            continue
        b = br[0]
        t2.append(f'<tr><th>{label}</th><td>{len(br):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td><td>{won(g.total_for(b, 24))}원</td></tr>')
    t3 = []
    for ni in range(3):
        br = sorted([r for r in rs if r[1] == ni], key=g.sortkey)
        if not br:
            continue
        b = br[0]
        t3.append(f'<tr><th>{NET_NAMES[ni]}</th><td>{len(br):,}개</td><td>{len({r[0] for r in br})}개사</td>'
                  f'<td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td></tr>')

    top = rs[:10]
    cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(top))
    life_top = life_rows[:5]
    life_cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(life_top))
    best15 = sorted([r for r in rs if r[5] == 15], key=g.sortkey)[0]

    qa = [
        ('10GB~15GB 알뜰폰 요금제는 몇 개인가요?',
         f'{DATADATE} 기준 수집 요금제 {len(ROWS):,}개 중 데이터 10GB~15GB 구간 요금제는 {n:,}개(통신사 {n_car}개사)입니다. '
         f'이 중 평생할인은 {n_life:,}개, 통화 무제한은 {n_unlim:,}개, 데이터 소진 후 QoS 속도 제한이 있는 요금제는 {n_qos:,}개입니다.'),
        ('10GB~15GB 구간 최저가는 얼마인가요?',
         f'{DATADATE} 기준 현재 월 요금이 가장 낮은 요금제는 {CARRIERS[best[0]]} {best[3]}({best[4]}) 월 {won(best[10])}원입니다. '
         f'다만 기간할인 요금제는 할인 기간이 끝나면 정가로 오르므로 12개월 총액 {won(g.total_for(best, 12))}원, 24개월 총액 {won(g.total_for(best, 24))}원을 함께 확인하세요. '
         f'15GB 요금제 중 최저가는 {CARRIERS[best15[0]]} {best15[3]} 월 {won(best15[10])}원입니다.'),
        ('10GB~15GB면 어떤 사용량에 맞나요?',
         '매일 영상 30분~1시간, 지도·메신저·음악을 꾸준히 쓰는 직장인·보통 사용량에 맞는 구간입니다. '
         '데이터를 다 쓰면 속도가 제한(QoS)되는 요금제와 추가 과금(22.53원/MB 등)되는 요금제가 있으니 소진 후 조건을 확인하고, 핫스팟(테더링)이 필요한지도 함께 보세요.'),
        ('통화 무제한과 통화 300분 요금제는 어떻게 다른가요?',
         f'10GB~15GB 구간 {n:,}개 중 음성 통화가 무제한인 요금제는 {n_unlim:,}개, 통화 분수가 정해진 요금제는 {n - n_unlim:,}개입니다. '
         '통화를 많이 한다면 통화 무제한 요금제를, 데이터 위주라면 통화 분수가 있어도 저렴한 요금제가 유리할 수 있습니다.'),
        ('10GB~15GB 평생할인 요금제 최저가는?',
         (f'평생할인 요금제는 {n_life:,}개이고, 가장 싼 요금제는 {CARRIERS[life_best[0]]} {life_best[3]}({life_best[4]}) 월 {won(life_best[10])}원입니다. '
          f'평생할인은 할인 기간 없이 같은 월 요금이 유지되는 표기 기준의 요금제입니다.' if life_best else '수집 데이터에는 없습니다.')),
    ]
    title = '10GB~15GB 알뜰폰 요금제 최저가 비교 — 직장인·보통 사용량 | 알뜰픽'
    desc = (f'데이터 10GB~15GB 알뜰폰 요금제 {n:,}개({n_car}개사)를 10·11·12·15GB 구간과 통화·QoS·평생할인별로 정리. '
            f'{DATADATE} 기준 최저 {won(best[10])}원부터 12·24개월 총액으로 비교합니다.')
    keywords = ('알뜰폰 10GB, 알뜰폰 15GB, 10GB 요금제, 15GB 요금제, 알뜰폰 10GB 추천, 알뜰폰 15GB 추천, 직장인 알뜰폰, '
                '보통 사용량 알뜰폰, 알뜰폰 최저가, 알뜰요금제, 알뜰픽')
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': '10GB~15GB 알뜰폰 요금제', 'item': anchor},
    ], qa, kind='WebPage', extra=carrier_itemlist(anchor, top, 'top10', '10GB~15GB 알뜰폰 최저가'), date=GEN_DATE)

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">10GB~15GB</span>',
        '10GB~15GB · 직장인·보통 사용량',
        '10GB~15GB 알뜰폰 요금제 최저가 비교',
        f'데이터 10GB~15GB 구간 알뜰폰 요금제 {n:,}개를 10·11·12·15GB 구간과 통화·QoS·평생할인 조건별로 정리했습니다. '
        f'직장인·보통 사용량에 맞는 요금제를 12·24개월 총액으로 비교하세요.',
        f'10GB~15GB {n:,}개 · {n_car}개사 · {DATADATE} 기준',
        f'<a class="maincta" href="../../10gb/" data-ap-clk="guide">10GB 이상 전체 요금제 보기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">10GB~15GB 요금제</div><div class="tv">{n:,}개</div><div class="ts">{n_car}개사 · 최저 {won(best[10])}원~</div></div>
      <div class="tile"><div class="tl">15GB 요금제</div><div class="tv">{len([r for r in rs if r[5] == 15]):,}개</div><div class="ts">최저 {won(best15[10])}원~</div></div>
      <div class="tile"><div class="tl">평생할인</div><div class="tv">{n_life:,}개</div><div class="ts">{("최저 " + won(life_best[10]) + "원~") if life_best else "—"}</div></div>
      <div class="tile"><div class="tl">통화 무제한</div><div class="tv">{n_unlim:,}개</div><div class="ts">QoS 있음 {n_qos:,}개</div></div>
    </div>
  </section>

  <section class="intro" aria-label="10GB~15GB 요금제 고르기">
    <p><b>10GB~15GB 알뜰폰 요금제</b>는 전체 수집 요금제 {len(ROWS):,}개의 약 {pct(n, len(ROWS))}%를 차지하는 보통 사용량 구간입니다. 15GB 요금제가 {len([r for r in rs if r[5] == 15]):,}개로 가장 많고, 10GB·11GB·12GB 요금제도 함께 있습니다.</p>
    <p><b>비교 기준</b> — ‘현재 월 요금’은 통신사 표시 할인가(페이백 미반영)이고, 기간할인 요금제는 할인 기간이 끝나면 정가로 오릅니다. ‘12·24개월 총액’은 할인 기간은 현재 월 요금, 할인 종료 후는 정가로 합산하고 확인된 유심비(1회)를 더한 값입니다.</p>
  </section>

  <section id="band-table"><h2 class="sec-h2">데이터 용량별 요금제 수와 최저가</h2>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>데이터 구간</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th><th>24개월 총액</th></tr></thead>
    <tbody>{''.join(t1)}</tbody></table></div>
  </section>

  <section id="cond-table"><h2 class="sec-h2">통화·QoS·할인 방식별 최저가</h2>
    <p class="note">같은 10GB~15GB 구간에서도 통화 제공량과 데이터 소진 후 조건(QoS 속도 제한 또는 과금), 할인 방식에 따라 실제 부담이 달라집니다.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>조건</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th><th>24개월 총액</th></tr></thead>
    <tbody>{''.join(t2)}</tbody></table></div>
  </section>

  <section id="net-table"><h2 class="sec-h2">통신망별 10GB~15GB 최저가</h2>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>통신망</th><th>요금제 수</th><th>통신사 수</th><th>최저 월 요금</th></tr></thead>
    <tbody>{''.join(t3)}</tbody></table></div>
  </section>

  <section id="top-data10"><h2 class="sec-h2">10GB~15GB 알뜰폰 최저가 TOP {len(top)}</h2>
    <p class="note">데이터 10GB~15GB 요금제 {n:,}개 중 현재 월 요금이 낮은 순서로 {len(top)}개입니다. 같은 가격이면 데이터가 많은 순서입니다. 전체는 <a href="../../10gb/">10GB 이상 페이지</a>와 <a href="../../15gb/">15GB 이상 페이지</a>에서 볼 수 있습니다.</p>
    <div class="plist" role="list" aria-label="10GB~15GB 알뜰폰 최저가">{cards}</div>
  </section>

  <section id="top-data10-life"><h2 class="sec-h2">10GB~15GB 평생할인 최저가 TOP {len(life_top)}</h2>
    <p class="note">할인 기간이 없어 요금이 유지되는 평생할인 요금제 {n_life:,}개 중 현재 월 요금이 낮은 순서입니다. 평생할인과 기간할인의 계산법은 <a href="../lifetime-vs-promo/">평생요금제 vs 기간할인 가이드</a>에서 확인하세요.</p>
    <div class="plist" role="list" aria-label="10GB~15GB 평생할인 최저가">{life_cards}</div>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>가입 전 꼭 확인하세요</h3>
      <p class="small">10GB~15GB 요금제는 데이터 소진 후 QoS 속도 제한과 추가 과금(22.53원/MB 등) 조건이 요금제마다 다르고, 기간할인은 할인 종료 후 정가로 오릅니다. 데이터·요금 기준일 {DATADATE}.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# ---------- 신규 가이드 12: /guide/data-100gb/ ----------
def build_guide_data100():
    gslug = 'guide/data-100gb'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    rs = sorted([r for r in ROWS if r[5] >= 100], key=g.sortkey)
    n = len(rs); best = rs[0]; n_car = len({r[0] for r in rs})
    life_rows = sorted([r for r in rs if g.is_life(r)], key=g.sortkey)
    n_life = len(life_rows); life_best = life_rows[0] if life_rows else None
    n_5g = len([r for r in rs if r[2] == 1]); n_lte = len([r for r in rs if r[2] == 0])
    q5 = len([r for r in rs if r[6] >= 0 and g.QOS[r[6]] == '5Mbps'])
    q10 = len([r for r in rs if r[6] >= 0 and g.QOS[r[6]] == '10Mbps'])

    bands = [('100GB ~ 120GB', lambda r: 100 <= r[5] < 120), ('120GB ~ 150GB', lambda r: 120 <= r[5] < 150),
             ('150GB ~ 180GB', lambda r: 150 <= r[5] < 180), ('180GB ~ 200GB', lambda r: 180 <= r[5] < 200),
             ('200GB 이상', lambda r: r[5] >= 200)]
    t1 = []
    for label, fn in bands:
        br = sorted([r for r in rs if fn(r)], key=g.sortkey)
        if not br:
            continue
        b = br[0]
        t1.append(f'<tr><th>{label}</th><td>{len(br):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td><td>{won(g.total_for(b, 24))}원</td></tr>')
    conds = [('QoS 5Mbps', lambda r: r[6] >= 0 and g.QOS[r[6]] == '5Mbps'),
             ('QoS 10Mbps', lambda r: r[6] >= 0 and g.QOS[r[6]] == '10Mbps'),
             ('그 외 QoS(3Mbps 이하)', lambda r: r[6] >= 0 and g.QOS[r[6]] not in ('5Mbps', '10Mbps')),
             ('전체 무제한(QoS 없음)', lambda r: r[6] < 0 and r[5] >= 9999),
             ('QoS 없음(소진 후 과금·차단)', lambda r: r[6] < 0 and r[5] < 9999),
             ('평생할인', g.is_life)]
    t2 = []
    for label, fn in conds:
        br = sorted([r for r in rs if fn(r)], key=g.sortkey)
        if not br:
            continue
        b = br[0]
        t2.append(f'<tr><th>{label}</th><td>{len(br):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td><td>{won(g.total_for(b, 24))}원</td></tr>')
    t3 = []
    for label, fn in [('LTE', lambda r: r[2] == 0), ('5G', lambda r: r[2] == 1), ('기타', lambda r: r[2] == 2)]:
        br = sorted([r for r in rs if fn(r)], key=g.sortkey)
        if not br:
            continue
        b = br[0]
        t3.append(f'<tr><th>{label}</th><td>{len(br):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td><td>{won(g.total_for(b, 24))}원</td></tr>')

    top = rs[:10]
    cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(top))
    life_top = life_rows[:5]
    life_cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(life_top))

    qa = [
        ('100GB 이상 대용량 알뜰폰 요금제는 몇 개인가요?',
         f'{DATADATE} 기준 데이터 100GB 이상 알뜰폰 요금제는 {n:,}개(통신사 {n_car}개사)입니다. '
         f'이 중 5G 요금제가 {n_5g:,}개, LTE가 {n_lte:,}개이고, QoS 5Mbps 요금제가 {q5:,}개, 10Mbps가 {q10:,}개입니다.'),
        ('100GB 이상 최저가는 얼마인가요?',
         f'{DATADATE} 기준 현재 월 요금이 가장 낮은 요금제는 {CARRIERS[best[0]]} {best[3]}({best[4]}) 월 {won(best[10])}원입니다. '
         f'다만 기간할인이면 할인 종료 후 정가로 오르므로 12개월 총액 {won(g.total_for(best, 12))}원, 24개월 총액 {won(g.total_for(best, 24))}원을 함께 확인하세요.'),
        ('QoS 5Mbps와 10Mbps는 얼마나 다른가요?',
         '데이터를 다 쓴 뒤에도 계속 쓸 수 있는 속도입니다. 5Mbps는 SD 화질 영상·메신저·웹서핑이 가능한 수준, 10Mbps는 HD 영상 스트리밍이나 핫스팟 공유가 더 수월한 수준입니다. '
         f'100GB 이상에서 5Mbps 요금제는 {q5:,}개, 10Mbps 요금제는 {q10:,}개이며 10Mbps가 월 요금이 더 높은 편입니다.'),
        ('100GB 이상 평생할인 요금제 최저가는?',
         (f'평생할인 요금제는 {n_life:,}개이고, 가장 싼 요금제는 {CARRIERS[life_best[0]]} {life_best[3]}({life_best[4]}) 월 {won(life_best[10])}원입니다. '
          f'대용량은 기간할인 요금제의 첫 달·할인 기간 가격이 낮게 보이는 경우가 많아 정가와 12·24개월 총액을 꼭 비교하세요.' if life_best else '수집 데이터에는 없습니다.')),
        ('100GB를 다 쓰면 어떻게 되나요?',
         '요금제마다 다릅니다. QoS 요금제는 정해진 속도(1·3·5·10Mbps 등)로 계속 쓸 수 있고, QoS가 없는 요금제는 추가 과금(예: 22.53원/MB)되거나 차단될 수 있습니다. '
         '핫스팟(테더링)·데이터쉐어링 제공 여부도 요금제별로 다르니 신청 전 공식 안내를 확인하세요.'),
    ]
    title = '100GB 이상 대용량 알뜰폰 요금제 최저가 — 5Mbps·10Mbps QoS 비교 | 알뜰픽'
    desc = (f'데이터 100GB 이상 대용량 알뜰폰 요금제 {n:,}개({n_car}개사)를 100~200GB 구간·5G/LTE·QoS 속도별로 비교. '
            f'{DATADATE} 기준 최저 {won(best[10])}원부터 12·24개월 총액으로 정리합니다.')
    keywords = ('100GB 알뜰폰, 알뜰폰 100GB, 알뜰폰 대용량 요금제, 100GB 요금제 추천, 알뜰폰 무제한, 알뜰폰 QoS, 5Mbps 무제한, 10Mbps 무제한, '
                '영상용 알뜰폰, 핫스팟 알뜰폰, 알뜰폰 최저가, 알뜰픽')
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': '100GB 이상 대용량 알뜰폰', 'item': anchor},
    ], qa, kind='WebPage', extra=carrier_itemlist(anchor, top, 'top10', '100GB 이상 대용량 최저가'), date=GEN_DATE)

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">100GB 이상</span>',
        '100GB 이상 · 영상·핫스팟용 대용량',
        '100GB 이상 대용량 알뜰폰 요금제 최저가',
        f'데이터 100GB 이상 알뜰폰 요금제 {n:,}개를 100~200GB 구간과 5G/LTE, QoS 속도별로 정리했습니다. '
        f'영상 스트리밍·핫스팟에 맞는 대용량 요금제를 12·24개월 총액으로 비교하세요.',
        f'100GB 이상 {n:,}개 · {n_car}개사 · 5G {n_5g:,}개 · {DATADATE} 기준',
        f'<a class="maincta" href="../../100gb/" data-ap-clk="guide">100GB 이상 전체 요금제 보기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">100GB 이상</div><div class="tv">{n:,}개</div><div class="ts">{n_car}개사 · 최저 {won(best[10])}원~</div></div>
      <div class="tile"><div class="tl">QoS 5Mbps</div><div class="tv">{q5:,}개</div><div class="ts">대용량 대표 속도</div></div>
      <div class="tile"><div class="tl">QoS 10Mbps</div><div class="tv">{q10:,}개</div><div class="ts">HD 영상·핫스팟 유리</div></div>
      <div class="tile"><div class="tl">평생할인</div><div class="tv">{n_life:,}개</div><div class="ts">{("최저 " + won(life_best[10]) + "원~") if life_best else "—"}</div></div>
    </div>
  </section>

  <section class="intro" aria-label="100GB 이상 요금제 고르기">
    <p><b>100GB 이상 대용량 알뜰폰 요금제</b>는 {n:,}개로 전체의 약 {pct(n, len(ROWS))}%입니다. 대부분( {q5 + q10:,}개)이 데이터 소진 후 일정 속도로 계속 쓰는 QoS 요금제이고, 5Mbps가 {q5:,}개로 가장 많습니다.</p>
    <p><b>비교 기준</b> — ‘현재 월 요금’은 통신사 표시 할인가(페이백 미반영)이고, 기간할인 요금제는 할인 기간이 끝나면 정가로 오릅니다. ‘12·24개월 총액’은 할인 기간은 현재 월 요금, 할인 종료 후는 정가로 합산하고 확인된 유심비(1회)를 더한 값입니다.</p>
  </section>

  <section id="band-table"><h2 class="sec-h2">100GB 이상 데이터 구간별 최저가</h2>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>데이터 구간</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th><th>24개월 총액</th></tr></thead>
    <tbody>{''.join(t1)}</tbody></table></div>
  </section>

  <section id="qos-table"><h2 class="sec-h2">QoS 속도·할인 방식별 최저가</h2>
    <p class="note">데이터 소진 후 속도(QoS)와 할인 방식에 따라 같은 100GB 이상에서도 월 요금 차이가 큽니다. QoS 1·3·5·10Mbps 비교는 <a href="../unlimited-plans/">무제한 요금제 가이드</a>를 참고하세요.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>조건</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th><th>24개월 총액</th></tr></thead>
    <tbody>{''.join(t2)}</tbody></table></div>
  </section>

  <section id="tech-table"><h2 class="sec-h2">LTE·5G별 100GB 이상 최저가</h2>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>방식</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th><th>24개월 총액</th></tr></thead>
    <tbody>{''.join(t3)}</tbody></table></div>
  </section>

  <section id="top-data100"><h2 class="sec-h2">100GB 이상 대용량 알뜰폰 최저가 TOP {len(top)}</h2>
    <p class="note">데이터 100GB 이상 요금제 {n:,}개 중 현재 월 요금이 낮은 순서로 {len(top)}개입니다. 같은 가격이면 데이터가 많은 순서입니다. 전체는 <a href="../../100gb/">100GB 이상 페이지</a>에서 볼 수 있습니다.</p>
    <div class="plist" role="list" aria-label="100GB 이상 대용량 최저가">{cards}</div>
  </section>

  <section id="top-data100-life"><h2 class="sec-h2">100GB 이상 평생할인 최저가 TOP {len(life_top)}</h2>
    <p class="note">할인 기간이 없어 요금이 유지되는 평생할인 요금제 {n_life:,}개 중 현재 월 요금이 낮은 순서입니다. 평생할인과 기간할인의 계산법은 <a href="../lifetime-vs-promo/">평생요금제 vs 기간할인 가이드</a>에서 확인하세요.</p>
    <div class="plist" role="list" aria-label="100GB 이상 평생할인 최저가">{life_cards}</div>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>가입 전 꼭 확인하세요</h3>
      <p class="small">100GB 이상 대용량 요금제는 기간할인(할인 종료 후 정가 인상)이 많고, 데이터 소진 후 QoS 속도·추가 과금·핫스팟(테더링) 지원 여부가 요금제마다 다릅니다. 데이터·요금 기준일 {DATADATE}.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# ---------- 신규 가이드 13: /guide/5g-mvno/ ----------
def build_guide_5g():
    gslug = 'guide/5g-mvno'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    rs = sorted([r for r in ROWS if r[2] == 1], key=g.sortkey)
    n = len(rs); best = rs[0]; n_car = len({r[0] for r in rs})
    life_rows = sorted([r for r in rs if g.is_life(r)], key=g.sortkey)
    n_life = len(life_rows); life_best = life_rows[0] if life_rows else None
    n_unlim = len([r for r in rs if r[9] == 1]); n_lte = len([r for r in ROWS if r[2] == 0])

    t1 = []
    for ni in range(3):
        br = sorted([r for r in rs if r[1] == ni], key=g.sortkey)
        if not br:
            continue
        b = br[0]; bl = [r for r in br if g.is_life(r)]
        t1.append(f'<tr><th>{NET_NAMES[ni]}</th><td>{len(br):,}개</td><td>{len({r[0] for r in br})}개사</td>'
                  f'<td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
                  f'<td>{len(bl):,}개</td><td>{won(g.total_for(b, 12))}원</td></tr>')
    bands = [('10GB 미만', lambda r: r[5] < 10), ('10GB ~ 15GB', lambda r: 10 <= r[5] < 15), ('15GB ~ 30GB', lambda r: 15 <= r[5] < 30),
             ('30GB ~ 50GB', lambda r: 30 <= r[5] < 50), ('50GB ~ 100GB', lambda r: 50 <= r[5] < 100),
             ('100GB ~ 150GB', lambda r: 100 <= r[5] < 150), ('150GB 이상', lambda r: r[5] >= 150)]
    t2 = []
    for label, fn in bands:
        br = sorted([r for r in rs if fn(r)], key=g.sortkey)
        if not br:
            continue
        b = br[0]
        t2.append(f'<tr><th>{label}</th><td>{len(br):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td><td>{won(g.total_for(b, 24))}원</td></tr>')
    qconds = [('QoS 1Mbps', '1Mbps'), ('QoS 3Mbps', '3Mbps'), ('QoS 5Mbps', '5Mbps'), ('QoS 10Mbps', '10Mbps')]
    t3 = []
    for label, sp in qconds:
        br = sorted([r for r in rs if r[6] >= 0 and g.QOS[r[6]] == sp], key=g.sortkey)
        if not br:
            continue
        b = br[0]
        t3.append(f'<tr><th>{label}</th><td>{len(br):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td></tr>')
    br = sorted([r for r in rs if r[6] < 0], key=g.sortkey)
    if br:
        b = br[0]
        t3.append(f'<tr><th>QoS 없음(소진 후 과금·차단)</th><td>{len(br):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td></tr>')

    top = rs[:10]
    cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(top))
    life_top = life_rows[:5]
    life_cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(life_top))

    qa = [
        ('5G 알뜰폰 요금제는 몇 개인가요?',
         f'{DATADATE} 기준 5G 알뜰폰 요금제는 {n:,}개(통신사 {n_car}개사)입니다. LTE 요금제 {n_lte:,}개에 이어 많은 비중을 차지하며, '
         f'LG U+망 {len([r for r in rs if r[1] == 2]):,}개, KT망 {len([r for r in rs if r[1] == 1]):,}개, SKT망 {len([r for r in rs if r[1] == 0]):,}개 순입니다.'),
        ('5G 알뜰폰 최저가는 얼마인가요?',
         f'{DATADATE} 기준 현재 월 요금이 가장 낮은 5G 요금제는 {CARRIERS[best[0]]} {best[3]}({best[4]}) 월 {won(best[10])}원입니다. '
         f'5G 요금제는 할인 기간이 정해진 기간할인 요금제가 많으므로 12개월 총액 {won(g.total_for(best, 12))}원과 할인 후 정가를 함께 확인하세요.'),
        ('5G 알뜰폰과 LTE 알뜰폰은 무엇이 다른가요?',
         '5G 요금제는 5G 망에서 동작하는 요금제로, 같은 가격대에서 데이터 제공량이 큰 경우가 많습니다. 다만 체감 속도는 쓰는 지역의 5G 커버리지와 주파수에 좌우되고, '
         '5G 요금제를 고르면 5G를 지원하는 자급제폰이 필요합니다. 데이터 사용량만 크다면 LTE 대용량 요금제가 더 저렴할 수 있습니다.'),
        ('5G에도 QoS(데이터 소진 후 속도 제한)가 있나요?',
         f'있습니다. 5G 요금제 {n:,}개 중 QoS 1Mbps {len([r for r in rs if r[6] >= 0 and g.QOS[r[6]] == "1Mbps"]):,}개, 3Mbps {len([r for r in rs if r[6] >= 0 and g.QOS[r[6]] == "3Mbps"]):,}개, '
         f'5Mbps {len([r for r in rs if r[6] >= 0 and g.QOS[r[6]] == "5Mbps"]):,}개, 10Mbps {len([r for r in rs if r[6] >= 0 and g.QOS[r[6]] == "10Mbps"]):,}개입니다. 속도별 차이는 무제한 요금제 가이드에서 확인하세요.'),
        ('5G 평생할인 요금제 최저가는?',
         (f'5G 평생할인 요금제는 {n_life:,}개이고, 가장 싼 요금제는 {CARRIERS[life_best[0]]} {life_best[3]}({life_best[4]}) 월 {won(life_best[10])}원입니다. '
          f'평생할인은 할인 기간이 없어 같은 월 요금이 유지되는 표기 기준의 요금제입니다.' if life_best else '수집 데이터에는 없습니다.')),
    ]
    title = '5G 알뜰폰 요금제 최저가 총정리 — SKT·KT·LG U+망·데이터별 비교 | 알뜰픽'
    desc = (f'5G 알뜰폰 요금제 {n:,}개({n_car}개사)를 SKT·KT·LG U+ 망과 데이터 구간·QoS 속도별로 비교. '
            f'{DATADATE} 기준 최저 {won(best[10])}원부터 LTE와의 차이, 12·24개월 총액까지 정리합니다.')
    keywords = ('5G 알뜰폰, 5G 알뜰폰 요금제, 5G 요금제 추천, 알뜰폰 5G 최저가, 5G 무제한, 5G QoS, 5G 대용량, '
                'LG U+망 5G, KT망 5G, SKT망 5G, 알뜰폰 최저가, 알뜰픽')
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': '5G 알뜰폰 요금제', 'item': anchor},
    ], qa, kind='WebPage', extra=carrier_itemlist(anchor, top, 'top10', '5G 알뜰폰 최저가'), date=GEN_DATE)

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">5G 알뜰폰</span>',
        '5G · 속도·데이터 비교',
        '5G 알뜰폰 요금제 최저가 총정리',
        f'5G 알뜰폰 요금제 {n:,}개를 SKT·KT·LG U+ 망과 데이터 구간, QoS 속도별로 비교했습니다. '
        f'속도와 데이터 제공량을 함께 놓고 12·24개월 총액으로 고르세요.',
        f'5G {n:,}개 · {n_car}개사 · 평생할인 {n_life:,}개 · {DATADATE} 기준',
        f'<a class="maincta" href="../../5g/" data-ap-clk="guide">5G 알뜰폰 전체 요금제 보기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">5G 요금제</div><div class="tv">{n:,}개</div><div class="ts">{n_car}개사 · 최저 {won(best[10])}원~</div></div>
      <div class="tile"><div class="tl">LG U+망</div><div class="tv">{len([r for r in rs if r[1] == 2]):,}개</div><div class="ts">5G 최다</div></div>
      <div class="tile"><div class="tl">KT망</div><div class="tv">{len([r for r in rs if r[1] == 1]):,}개</div><div class="ts">평생할인 다수</div></div>
      <div class="tile"><div class="tl">평생할인</div><div class="tv">{n_life:,}개</div><div class="ts">{("최저 " + won(life_best[10]) + "원~") if life_best else "—"}</div></div>
    </div>
  </section>

  <section class="intro" aria-label="5G 알뜰폰 고르기">
    <p><b>5G 알뜰폰 요금제</b>는 {n:,}개로 LTE 요금제({n_lte:,}개)에 이어 큰 비중을 차지합니다. 5G는 같은 요금대에서 데이터 제공량이 큰 경우가 많고, 15GB 이상·100GB 이상 대용량 구간에 특히 많습니다. 통화 무제한 요금제도 {n_unlim:,}개 있습니다.</p>
    <p><b>고를 때 확인할 것</b> — ① 내가 쓰는 지역의 5G 커버리지와 기기의 5G 지원 여부 ② 데이터 소진 후 QoS 속도(1·3·5·10Mbps) ③ 할인 기간(평생할인 vs 기간할인)과 24개월 총액 ④ 통화 제공량(무제한 vs 분 제공).</p>
  </section>

  <section id="net-table"><h2 class="sec-h2">5G 통신망별 요금제 수와 최저가</h2>
    <p class="note">같은 5G라도 통신망(SKT·KT·LG U+)에 따라 요금제 수와 최저가가 다릅니다. 개별 통신사는 <a href="../../carriers/">통신사 45곳 페이지</a>에서 확인하세요.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>통신망</th><th>5G 요금제 수</th><th>통신사 수</th><th>최저 월 요금</th><th>평생할인</th><th>12개월 총액</th></tr></thead>
    <tbody>{''.join(t1)}</tbody></table></div>
  </section>

  <section id="band-table"><h2 class="sec-h2">5G 데이터 구간별 최저가</h2>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>데이터 구간</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th><th>24개월 총액</th></tr></thead>
    <tbody>{''.join(t2)}</tbody></table></div>
  </section>

  <section id="qos-table"><h2 class="sec-h2">5G QoS 속도별 최저가</h2>
    <p class="note">5G 요금제도 데이터를 다 쓰면 정해진 속도(QoS)로 계속 쓰는 경우가 많습니다. 속도별 비교와 체감 차이는 <a href="../unlimited-plans/">무제한 요금제 가이드</a>를 참고하세요.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>QoS</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th></tr></thead>
    <tbody>{''.join(t3)}</tbody></table></div>
  </section>

  <section id="top-5g"><h2 class="sec-h2">5G 알뜰폰 최저가 TOP {len(top)}</h2>
    <p class="note">5G 알뜰폰 요금제 {n:,}개 중 현재 월 요금이 낮은 순서로 {len(top)}개입니다. 같은 가격이면 데이터가 많은 순서입니다. 전체는 <a href="../../5g/">5G 알뜰폰 페이지</a>에서 볼 수 있습니다.</p>
    <div class="plist" role="list" aria-label="5G 알뜰폰 최저가">{cards}</div>
  </section>

  <section id="top-5g-life"><h2 class="sec-h2">5G 평생할인 최저가 TOP {len(life_top)}</h2>
    <p class="note">할인 기간이 없어 요금이 유지되는 5G 평생할인 요금제 {n_life:,}개 중 현재 월 요금이 낮은 순서입니다. 할인 기간이 있는 5G 요금제는 24개월 총액을 함께 보세요.</p>
    <div class="plist" role="list" aria-label="5G 평생할인 최저가">{life_cards}</div>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>가입 전 꼭 확인하세요</h3>
      <p class="small">5G는 지역·기기별 커버리지와 지원 여부가 다르며, 5G 요금제는 기간할인이 많아 할인 종료 후 정가로 오를 수 있습니다. 데이터 소진 후 QoS와 핫스팟 지원 여부도 요금제마다 다릅니다. 데이터·요금 기준일 {DATADATE}.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# ---------- 신규 가이드 14: /guide/call-only/ ----------
YOUTH_NAME_RE = re.compile(r'청소년|주니어|키즈|어린이|만 ?4세|만 ?12세')


def build_guide_callonly():
    gslug = 'guide/call-only'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    rs = sorted([r for r in ROWS if r[9] == 1 and 0 < r[5] <= 3 and not YOUTH_NAME_RE.search(str(r[3]))], key=g.sortkey)
    n = len(rs); best = rs[0]; n_car = len({r[0] for r in rs})
    life_rows = sorted([r for r in rs if g.is_life(r)], key=g.sortkey)
    n_life = len(life_rows); life_best = life_rows[0] if life_rows else None
    n_vu_all = len([r for r in ROWS if r[9] == 1])

    bands = [('500MB 이하', lambda r: r[5] <= 0.5), ('500MB 초과 ~ 1GB', lambda r: 0.5 < r[5] <= 1),
             ('1GB 초과 ~ 2GB', lambda r: 1 < r[5] <= 2), ('2GB 초과 ~ 3GB', lambda r: 2 < r[5] <= 3)]
    t1 = []
    for label, fn in bands:
        br = sorted([r for r in rs if fn(r)], key=g.sortkey)
        if not br:
            continue
        b = br[0]
        t1.append(f'<tr><th>{label}</th><td>{len(br):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td><td>{won(g.total_for(b, 24))}원</td></tr>')
    t2 = []
    for ni in range(3):
        br = sorted([r for r in rs if r[1] == ni], key=g.sortkey)
        if not br:
            continue
        b = br[0]
        t2.append(f'<tr><th>{NET_NAMES[ni]}</th><td>{len(br):,}개</td><td>{len({r[0] for r in br})}개사</td>'
                  f'<td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td></tr>')

    top = rs[:10]
    cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(top))
    life_top = life_rows[:5]
    life_cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(life_top))

    qa = [
        ('통화 무제한 저용량 알뜰폰 요금제는 몇 개인가요?',
         f'{DATADATE} 기준 음성 통화가 무제한이면서 데이터 3GB 이하인 알뜰폰 요금제는 {n:,}개(통신사 {n_car}개사)입니다. '
         f'전체 통화 무제한 요금제 {n_vu_all:,}개 중 데이터가 적고 통화 위주인 요금제를 모은 것입니다. 청소년·자녀 전용 요금제는 제외했습니다.'),
        ('통화 위주 저용량 요금제 최저가는?',
         f'{DATADATE} 기준 현재 월 요금이 가장 낮은 요금제는 {CARRIERS[best[0]]} {best[3]}({best[4]}) 월 {won(best[10])}원입니다. '
         f'초저가·0원 요금제는 선불·프로모션 조건과 유심비가 다르므로 신청 전 공식 안내를 확인하세요.'),
        ('서브폰·업무용으로 어떤 요금제가 맞나요?',
         '두 번째 번호·업무용 서브폰은 통화 무제한 + 1GB~3GB 데이터면 충분한 경우가 많습니다. '
         f'1GB 이하 요금제는 {len([r for r in rs if r[5] <= 1]):,}개, 2~3GB 요금제는 {len([r for r in rs if r[5] > 1]):,}개입니다. '
         '듀얼심·eSIM으로 한 기기에 두 번호를 쓰는 방법은 eSIM·듀얼심 가이드에서 확인하세요.'),
        ('어르신·효도폰 요금제와 무엇이 다른가요?',
         '어르신·효도폰은 데이터 1GB 이하·통화 무제한에 집중한 경우가 많아 효도폰 가이드에서 따로 정리했습니다. '
         '이 페이지는 데이터 1~3GB를 함께 쓰는 서브폰·업무용·두 번째 번호까지 폭넓게 비교합니다.'),
        ('통화 무제한 저용량 평생할인 최저가는?',
         (f'평생할인 요금제는 {n_life:,}개이고, 가장 싼 요금제는 {CARRIERS[life_best[0]]} {life_best[3]}({life_best[4]}) 월 {won(life_best[10])}원입니다. '
          f'평생할인은 할인 기간 없이 같은 월 요금이 유지되는 표기 기준의 요금제입니다.' if life_best else '수집 데이터에는 없습니다.')),
    ]
    title = '통화 무제한 저용량 알뜰폰 요금제 — 서브폰·업무용 최저가 비교 | 알뜰픽'
    desc = (f'통화 무제한이면서 데이터 3GB 이하인 알뜰폰 요금제 {n:,}개({n_car}개사)를 500MB·1GB·2GB·3GB 구간별로 비교. '
            f'{DATADATE} 기준 최저 {won(best[10])}원부터 12·24개월 총액으로 정리합니다.')
    keywords = ('통화 무제한 저용량, 서브폰 요금제, 업무용 알뜰폰, 세컨폰 요금제, 두번째 번호 요금제, 알뜰폰 통화 무제한, '
                '알뜰폰 1GB, 알뜰폰 3GB, 알뜰폰 최저가, 알뜰픽')
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': '통화 무제한 저용량 요금제', 'item': anchor},
    ], qa, kind='WebPage', extra=carrier_itemlist(anchor, top, 'top10', '통화 무제한·저용량 최저가'), date=GEN_DATE)

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">통화 위주·저용량</span>',
        '통화 위주·저용량 · 서브폰·업무용',
        '통화 무제한 저용량 알뜰폰 요금제 최저가',
        f'통화는 무제한으로 쓰고 데이터는 3GB 이하로 충분한 서브폰·업무용·두 번째 번호용 알뜰폰 요금제 {n:,}개를 모았습니다. '
        f'500MB·1GB·2GB·3GB 구간별 최저가와 12·24개월 총액을 비교하세요.',
        f'통화 무제한 · 데이터 3GB 이하 {n:,}개 · {n_car}개사 · {DATADATE} 기준',
        f'<a class="maincta" href="../../unlimited-call/" data-ap-clk="guide">통화 무제한 요금제 전체 보기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">통화 무제한 · 3GB 이하</div><div class="tv">{n:,}개</div><div class="ts">{n_car}개사 · 최저 {won(best[10])}원~</div></div>
      <div class="tile"><div class="tl">1GB 이하</div><div class="tv">{len([r for r in rs if r[5] <= 1]):,}개</div><div class="ts">최저 {won(sorted([r for r in rs if r[5] <= 1], key=g.sortkey)[0][10]) if [r for r in rs if r[5] <= 1] else 0}원~</div></div>
      <div class="tile"><div class="tl">2~3GB</div><div class="tv">{len([r for r in rs if r[5] > 1]):,}개</div><div class="ts">서브폰·업무용</div></div>
      <div class="tile"><div class="tl">평생할인</div><div class="tv">{n_life:,}개</div><div class="ts">{("최저 " + won(life_best[10]) + "원~") if life_best else "—"}</div></div>
    </div>
  </section>

  <section class="intro" aria-label="통화 위주 저용량 요금제 고르기">
    <p><b>통화 무제한 저용량 요금제</b>는 음성 통화가 무제한이면서 데이터가 3GB 이하인 알뜰폰 요금제입니다. 서브폰, 업무용 두 번째 번호, 통화 위주 사용자에게 맞고, 데이터를 조금 더 쓴다면 1GB·2GB·3GB 구간을 고르면 됩니다.</p>
    <p><b>고를 때 확인할 것</b> — ① 통화 무제한의 공정 사용 조건(일·월 통화량 제한) ② 데이터 소진 후 QoS 또는 과금 ③ 할인 기간(평생할인 여부) ④ 문자 제공량 ⑤ 유심·eSIM 비용과 셀프개통 방법.</p>
  </section>

  <section id="band-table"><h2 class="sec-h2">데이터 구간별 통화 무제한 최저가</h2>
    <p class="note">모두 음성 통화가 무제한인 요금제 중 데이터 구간별로 현재 월 요금이 가장 낮은 요금제를 골랐습니다. ‘24개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함합니다.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>데이터 구간</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th><th>24개월 총액</th></tr></thead>
    <tbody>{''.join(t1)}</tbody></table></div>
  </section>

  <section id="net-table"><h2 class="sec-h2">통신망별 통화 무제한 저용량 최저가</h2>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>통신망</th><th>요금제 수</th><th>통신사 수</th><th>최저 월 요금</th></tr></thead>
    <tbody>{''.join(t2)}</tbody></table></div>
  </section>

  <section id="top-callonly"><h2 class="sec-h2">통화 무제한 · 데이터 3GB 이하 최저가 TOP {len(top)}</h2>
    <p class="note">통화 무제한·데이터 3GB 이하 요금제 {n:,}개 중 현재 월 요금이 낮은 순서로 {len(top)}개입니다. 같은 가격이면 데이터가 많은 순서입니다. 청소년·자녀 전용 요금제는 제외했습니다.</p>
    <div class="plist" role="list" aria-label="통화 무제한 저용량 최저가">{cards}</div>
  </section>

  <section id="top-callonly-life"><h2 class="sec-h2">통화 무제한 저용량 평생할인 최저가 TOP {len(life_top)}</h2>
    <p class="note">할인 기간이 없어 요금이 유지되는 평생할인 요금제 {n_life:,}개 중 현재 월 요금이 낮은 순서입니다. 어르신·효도폰용 통화 무제한·1GB 이하는 <a href="../senior-plans/">효도폰 가이드</a>에서 확인하세요.</p>
    <div class="plist" role="list" aria-label="통화 무제한 저용량 평생할인 최저가">{life_cards}</div>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>가입 전 꼭 확인하세요</h3>
      <p class="small">‘통화 무제한’은 음성 통화 기준이며 공정 사용 조건(일·월 통화량 제한)과 문자 제공량은 요금제마다 다릅니다. 데이터 소진 후 과금·차단 조건과 기간할인 종료 후 정가도 함께 확인하세요. 데이터 기준일 {DATADATE}.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# ---------- 신규 가이드 15: /guide/under-20k/ ----------
def build_guide_under20k():
    gslug = 'guide/under-20k'
    anchor = f'{BASE}{gslug}/'
    prefix = '../../'
    rs = sorted([r for r in ROWS if 10001 <= r[10] <= 20000], key=g.sortkey)
    n = len(rs); best = rs[0]; n_car = len({r[0] for r in rs})
    life_rows = sorted([r for r in rs if g.is_life(r)], key=g.sortkey)
    n_life = len(life_rows); life_best = life_rows[0] if life_rows else None

    pbands = [('10,001 ~ 12,000원', 10001, 12000), ('12,001 ~ 15,000원', 12001, 15000),
              ('15,001 ~ 18,000원', 15001, 18000), ('18,001 ~ 20,000원', 18001, 20000)]
    t1 = []
    for label, lo, hi in pbands:
        br = sorted([r for r in rs if lo <= r[10] <= hi], key=g.sortkey)
        if not br:
            continue
        b = br[0]
        t1.append(f'<tr><th>{label}</th><td>{len(br):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td></tr>')
    dbands = [('1GB 이하', lambda r: 0 < r[5] <= 1), ('1GB 초과 ~ 5GB', lambda r: 1 < r[5] <= 5),
              ('5GB 초과 ~ 10GB', lambda r: 5 < r[5] <= 10), ('10GB 초과 ~ 15GB', lambda r: 10 < r[5] <= 15),
              ('15GB 초과 ~ 50GB', lambda r: 15 < r[5] <= 50), ('50GB 초과 ~ 100GB', lambda r: 50 < r[5] <= 100),
              ('100GB 초과', lambda r: r[5] > 100)]
    t2 = []
    for label, fn in dbands:
        br = sorted([r for r in rs if fn(r)], key=g.sortkey)
        if not br:
            continue
        b = br[0]
        t2.append(f'<tr><th>{label}</th><td>{len(br):,}개</td><td>월 {won(b[10])}원<br><span class="small">{plan_cell(b, 28)}</span></td>'
                  f'<td>{won(g.total_for(b, 12))}원</td><td>{won(g.total_for(b, 24))}원</td></tr>')

    top = rs[:10]
    cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(top))
    big = sorted([r for r in rs if r[5] > 100], key=g.sortkey)[:5]
    big_cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(big))
    life_top = life_rows[:5]
    life_cards = ''.join(g.card_html(r, i + 1, {}) for i, r in enumerate(life_top))

    qa = [
        ('월 1만~2만원대 알뜰폰 요금제는 몇 개인가요?',
         f'{DATADATE} 기준 현재 월 요금이 10,001원~20,000원인 알뜰폰 요금제는 {n:,}개(통신사 {n_car}개사)입니다. '
         f'이 중 평생할인 요금제는 {n_life:,}개이고, 1만 원 이하 요금제는 별도 가이드에서 확인할 수 있습니다.'),
        ('1만~2만원대 최저가는 얼마인가요?',
         f'{DATADATE} 기준 이 구간에서 현재 월 요금이 가장 낮은 요금제는 {CARRIERS[best[0]]} {best[3]}({best[4]}) 월 {won(best[10])}원입니다. '
         f'기간할인 요금제는 할인 종료 후 정가로 오르므로 12개월 총액 {won(g.total_for(best, 12))}원, 24개월 총액 {won(g.total_for(best, 24))}원을 함께 확인하세요.'),
        ('2만 원 이하로 100GB 이상 쓸 수 있나요?',
         f'가능합니다. 월 10,001~20,000원이면서 데이터가 100GB를 넘는 요금제는 {len(big)}개가 넘고( {len([r for r in rs if r[5] > 100]):,}개), '
         f'최저가는 {CARRIERS[big[0][0]]} {big[0][3]}({big[0][4]}) 월 {won(big[0][10])}원입니다. 다만 기간할인이라 할인 후 정가가 오를 수 있습니다.'),
        ('1만 원 이하 요금제와 어떻게 다른가요?',
         '1만 원 이하 요금제는 0원·초저가 프로모션이 많고 데이터가 적은 경우가 많습니다. 1만~2만원대는 데이터 5~15GB·통화 무제한 요금제가 많아, '
         '조금 더 내고 데이터·통화 여유를 얻는 구간입니다. 1만 원 이하 전체는 월 1만 원 이하 가이드에서 볼 수 있습니다.'),
        ('1만~2만원대 평생할인 최저가는?',
         (f'평생할인 요금제는 {n_life:,}개이고, 가장 싼 요금제는 {CARRIERS[life_best[0]]} {life_best[3]}({life_best[4]}) 월 {won(life_best[10])}원입니다. '
          f'평생할인은 할인 기간이 없어 같은 월 요금이 유지되는 표기 기준의 요금제입니다.' if life_best else '수집 데이터에는 없습니다.')),
    ]
    title = '월 1만~2만원대 알뜰폰 요금제 최저가 — 데이터 구간별 비교 | 알뜰픽'
    desc = (f'현재 월 10,001~20,000원 알뜰폰 요금제 {n:,}개({n_car}개사)를 가격대·데이터 구간별로 정리. '
            f'{DATADATE} 기준 최저 {won(best[10])}원부터 5GB·10GB·15GB·100GB 이상과 평생할인까지 비교합니다.')
    keywords = ('알뜰폰 2만원대, 알뜰폰 1만원대, 알뜰폰 2만원 요금제, 2만원 이하 알뜰폰, 알뜰폰 10GB, 알뜰폰 15GB, 알뜰폰 100GB, '
                '알뜰폰 최저가, 알뜰요금제, 알뜰픽')
    ld = guide_jsonld(anchor, title, desc, [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '알뜰폰 가이드', 'item': f'{BASE}guide/'},
        {'@type': 'ListItem', 'position': 3, 'name': '월 1만~2만원대 알뜰폰', 'item': anchor},
    ], qa, kind='WebPage', extra=carrier_itemlist(anchor, top, 'top10', '월 1만~2만원대 알뜰폰 최저가'), date=GEN_DATE)

    head = guide_header(
        gslug,
        '<a href="../">알뜰폰 가이드</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">1만~2만원대</span>',
        '1만~2만원대 · 가성비 구간',
        '월 1만~2만원대 알뜰폰 요금제 최저가',
        f'현재 월 요금이 10,001원~20,000원인 알뜰폰 요금제 {n:,}개를 가격대와 데이터 구간별로 정리했습니다. '
        f'1만~2만원대에서 5GB·10GB·15GB·100GB 이상과 평생할인을 12·24개월 총액으로 비교하세요.',
        f'1만~2만원대 {n:,}개 · {n_car}개사 · {DATADATE} 기준',
        f'<a class="maincta" href="../../" data-ap-clk="guide">알뜰픽 메인 앱에서 내 조건으로 찾기 →</a>', prefix)

    extra = f"""
  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">1만~2만원대</div><div class="tv">{n:,}개</div><div class="ts">{n_car}개사 · 최저 {won(best[10])}원~</div></div>
      <div class="tile"><div class="tl">5GB 초과 ~ 15GB</div><div class="tv">{len([r for r in rs if 5 < r[5] <= 15]):,}개</div><div class="ts">보통 사용량</div></div>
      <div class="tile"><div class="tl">100GB 초과</div><div class="tv">{len([r for r in rs if r[5] > 100]):,}개</div><div class="ts">최저 {won(big[0][10]) if big else 0}원~</div></div>
      <div class="tile"><div class="tl">평생할인</div><div class="tv">{n_life:,}개</div><div class="ts">{("최저 " + won(life_best[10]) + "원~") if life_best else "—"}</div></div>
    </div>
  </section>

  <section class="intro" aria-label="1만~2만원대 요금제 고르기">
    <p><b>월 1만~2만원대 알뜰폰 요금제</b>는 {n:,}개로 전체 수집 요금제의 약 {pct(n, len(ROWS))}%입니다. 0원·초저가 중심인 1만 원 이하와 달리 데이터 5~15GB와 통화 무제한 요금제가 많아, 조금 더 내고 사용량 여유를 얻는 구간입니다.</p>
    <p><b>비교 기준</b> — ‘현재 월 요금’은 통신사 표시 할인가(페이백 미반영)이고, 기간할인 요금제는 할인 기간이 끝나면 정가로 오릅니다. ‘12·24개월 총액’은 할인 기간은 현재 월 요금, 할인 종료 후는 정가로 합산하고 확인된 유심비(1회)를 더한 값입니다.</p>
  </section>

  <section id="price-table"><h2 class="sec-h2">가격대별 요금제 수와 최저가</h2>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>가격대</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th></tr></thead>
    <tbody>{''.join(t1)}</tbody></table></div>
  </section>

  <section id="data-table"><h2 class="sec-h2">1만~2만원대 데이터 구간별 최저가</h2>
    <p class="note">현재 월 10,001~20,000원 요금제 {n:,}개를 데이터 구간별로 나눠 현재 월 요금이 가장 낮은 요금제를 골랐습니다. 같은 가격이면 데이터가 많은 순서입니다.</p>
    <div class="tablewrap"><table class="dtable"><thead><tr><th>데이터 구간</th><th>요금제 수</th><th>최저 월 요금</th><th>12개월 총액</th><th>24개월 총액</th></tr></thead>
    <tbody>{''.join(t2)}</tbody></table></div>
  </section>

  <section id="top-under20k"><h2 class="sec-h2">월 1만~2만원대 알뜰폰 최저가 TOP {len(top)}</h2>
    <p class="note">현재 월 요금이 10,001~20,000원인 요금제 {n:,}개 중 낮은 순서로 {len(top)}개입니다. 같은 가격이면 데이터가 많은 순서입니다. 1만 원 이하는 <a href="../budget-under-10k/">월 1만 원 이하 가이드</a>에서 확인하세요.</p>
    <div class="plist" role="list" aria-label="월 1만~2만원대 알뜰폰 최저가">{cards}</div>
  </section>

  <section id="top-under20k-100gb"><h2 class="sec-h2">1만~2만원대 · 100GB 초과 최저가 TOP {len(big)}</h2>
    <p class="note">2만 원 이하에서 대용량을 찾는다면 이 5개를 먼저 보세요. 할인 종료 후 정가가 오르는 기간할인 요금제가 많으므로 12·24개월 총액을 꼭 확인하세요. 전체는 <a href="../../100gb/">100GB 이상 전체 보기 →</a>에서 확인할 수 있습니다.</p>
    <div class="plist" role="list" aria-label="1만~2만원대 100GB 초과 최저가">{big_cards}</div>
  </section>

  <section id="top-under20k-life"><h2 class="sec-h2">1만~2만원대 평생할인 최저가 TOP {len(life_top)}</h2>
    <p class="note">할인 기간이 없어 요금이 유지되는 평생할인 요금제 {n_life:,}개 중 현재 월 요금이 낮은 순서입니다. 평생할인과 기간할인의 계산법은 <a href="../lifetime-vs-promo/">평생요금제 vs 기간할인 가이드</a>에서 확인하세요.</p>
    <div class="plist" role="list" aria-label="1만~2만원대 평생할인 최저가">{life_cards}</div>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html(qa)}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>가입 전 꼭 확인하세요</h3>
      <p class="small">1만~2만원대에는 기간할인(할인 종료 후 정가 인상)과 평생할인이 섞여 있습니다. ‘현재 월 요금’은 표시 할인가(페이백 미반영)이고, 유심·eSIM 비용과 약정·조건은 요금제마다 다릅니다. 데이터 기준일 {DATADATE}.</p>
    </div>
  </section>
"""
    body = head + guide_footer(gslug, prefix, extra)
    return page(anchor, prefix, title, desc, keywords, 'index, follow', ld, body)


# =====================================================================
# llms.txt — LLM·검색 크롤러용 사이트 요약 (매일 자동 재생성)
# =====================================================================
def build_llms_txt(xml_locs):
    n_life = len(LIFE_ROWS)
    n_promo = len(PROMO_ROWS)
    unl = [r for r in ROWS if r[6] >= 0 or r[5] >= 9999]
    u10 = [r for r in ROWS if r[10] <= 10000]
    phones = load_phone_gear()
    n_urls = len(xml_locs)
    lines = []
    A = lines.append
    A('# 알뜰픽 (알픽, Altteul-Pick)')
    A('')
    A(f'> 알뜰폰(알뜰요금제) 요금제 {len(ROWS):,}개·통신사 {len(CARRIERS)}개사를 한눈에 비교하는 무료 알뜰폰 최저가 사이트. '
      f'평생요금제·기간할인·데이터 무제한(QoS)·0원·유심 무료·eSIM·밀리의서재·OTT 제휴 등 조건별 최저가, '
      f'인터넷 결합(SK브로드밴드·KT·LG U+), 통신사 45곳별 최저가, 자급제폰 + 알뜰폰 조합, 알뜰폰 가이드를 제공합니다.')
    A('')
    A(f'사이트: https://altteul-pick.github.io/ · 언어: 한국어(ko-KR) · 요금 데이터 기준일: {DATADATE} · 전체 사이트맵: https://altteul-pick.github.io/sitemap.xml ({n_urls:,} URL)')
    A('')
    A(f'## 데이터 범위 ({DATADATE} 기준)')
    A('')
    A(f'- 알뜰폰 요금제: 통신사 {len(CARRIERS)}개사 · 요금제 {len(ROWS):,}개 · 현재 월 최저 {won(min(r[10] for r in ROWS))}원~ (통신사 표시 할인가, 페이백 미반영)')
    A(f'- 평생할인 요금제 {n_life:,}개 · 기간할인 요금제 {n_promo:,}개 · 데이터 무제한(QoS 포함) {len(unl):,}개 (1Mbps {len(speed_rows("1Mbps")):,} · 3Mbps {len(speed_rows("3Mbps")):,} · 5Mbps {len(speed_rows("5Mbps")):,} · 10Mbps {len(speed_rows("10Mbps")):,})')
    A(f'- 0원 요금제 {len([r for r in ROWS if r[10] == 0]):,}개 · 월 1만 원 이하 {len(u10):,}개 · 유심 무료 표기 {len(USIMFREE_ROWS):,}개 · eSIM 표기 {len(ESIM_ROWS):,}개')
    A(f'- 자급제폰 시세·스펙 {len(phones)}종 (참고가 2026-12-22 공개 비교 기준, 쿠팡 파트너스 링크) — 메인 앱 `/#phones`, 조합 비교 `/guide/phone-plus-mvno/`')
    A(f'- 인터넷 결합: LG U+ 요금제 단위 확인 {len(COMB["uplus"]["strict"]):,}개 · SKT·SKB {len(COMB["skb"]["strict"]):,}개 · KT 요금제 단위 확인 중')
    A(f'- 갱신: 매일 04:30 KST 자동 수집·재생성 (요금·랜딩 페이지·sitemap·llms.txt) · 출처: 모요·세모통·알닷·폰비·우체국 알뜰폰·SK세븐모바일 공식·KT엠모바일 공식·각 사 공식 공개 데이터')
    A('')
    A('## 핵심 섹션 URL')
    A('')
    A('- 첫 화면(전체 요금제 비교 앱): https://altteul-pick.github.io/')
    A('  - 자급제폰 시세·스펙 비교: https://altteul-pick.github.io/#phones')
    A('- 인터넷 결합: https://altteul-pick.github.io/combine/')
    A('  - LG U+ 참 쉬운 가족 결합: https://altteul-pick.github.io/combine/uplus/')
    A('  - SKT·SKB 알뜰한 결합: https://altteul-pick.github.io/combine/skb/')
    A('  - KT 인터넷–MVNO 결합(요금제 단위 확인 중, noindex): https://altteul-pick.github.io/combine/kt/')
    A('- 통신사 45곳 최저가 허브: https://altteul-pick.github.io/carriers/')
    for slug in SLUG_BY_IDX:
        A(f'  - {SLUGS_NAME[slug]}: https://altteul-pick.github.io/carriers/{slug}/')
    A('- 알뜰폰 가이드 허브: https://altteul-pick.github.io/guide/')
    for gslug, gnav, gdot, gsub in g.GUIDE_NAV:
        if gslug == 'guide':
            continue
        A(f'  - {gnav} ({gsub}): https://altteul-pick.github.io/{gslug}/')
    A('- 조건별 랜딩 페이지:')
    for p in g.ALL_PAGES:
        if p['slug'] == 'carriers':
            continue
        A(f'  - {p["nav"]}: https://altteul-pick.github.io/{p["slug"]}/')
    A('')
    A('## 자주 묻는 질문 (FAQ)')
    A('')
    faq = [
        ('알뜰픽은 어떤 사이트인가요?',
         f'{DATADATE} 기준 알뜰폰 통신사 {len(CARRIERS)}개사의 요금제 {len(ROWS):,}개를 수집·중복 병합해 현재 월 요금, 할인 후 정가, 12개월 총액, 데이터·통화·QoS·제휴 혜택으로 비교하는 무료 알뜰폰 최저가 사이트입니다.'),
        ('가장 싼 알뜰폰 요금제는?',
         f'{DATADATE} 기준 가장 낮은 현재 월 요금은 {won(min(r[10] for r in ROWS))}원입니다. 0원 요금제는 {len([r for r in ROWS if r[10] == 0])}개이며, 할인 기간·조건·유심비는 요금제마다 다릅니다.'),
        ('평생요금제와 기간할인 요금제의 차이는?',
         '평생요금제는 할인 기간 없이 같은 월 요금이 유지되는 표기 기준의 요금제이고, 기간할인 요금제는 6·12·24개월 등 할인 기간이 끝나면 정가로 오릅니다. 12·24·36개월 총액으로 비교해야 합니다.'),
        ('알뜰폰 인터넷 결합은 어떻게 되나요?',
         'SK브로드밴드(알뜰한 결합)·KT(인터넷–MVNO 이동전화 결합)·LG U+(참 쉬운 가족 결합) 모두 알뜰폰 결합 상품이 있으며, 할인은 알뜰폰이 아니라 인터넷 요금에서 빠집니다. 요금제 단위로 공식 확인된 요금제는 /combine/에서 볼 수 있습니다.'),
        ('자급제폰과 알뜰폰을 같이 쓰면 얼마인가요?',
         f'자급제폰 {len(phones)}종 참고가와 알뜰폰 요금제 조합의 24개월 총액을 /guide/phone-plus-mvno/에서 비교합니다. 24개월 총액 = 자급제폰 참고가 + 요금제 24개월 총액(할인 종료 후 정가·확인된 유심비 1회 포함).'),
        ('eSIM으로 개통할 수 있나요?',
         f'요금제명에 eSIM이 표기된 알뜰폰 요금제는 {len(ESIM_ROWS):,}개입니다. eSIM 지원 여부·개통 방식은 기기와 통신사·요금제에 따라 다르므로 가입 전 공식 안내를 확인하세요.'),
    ]
    for q, a in faq:
        A(f'- Q: {q}')
        A(f'  A: {a}')
    A('')
    A('## 주의사항')
    A('')
    A('- 이 사이트의 모든 정보는 참고용이며 통신사·정부의 공식 자료가 아닙니다. 최종 요금·조건은 가입 전 각 통신사 공식 채널에서 확인하세요.')
    A('- ‘현재 월 요금’은 통신사 표시 할인가(페이백 미반영)이고, ‘12개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함합니다.')
    A('- 자급제폰 참고가는 2026-12-22 공개 비교 기준 참고가이며 실제 결제 금액과 다를 수 있습니다. 쿠팡 링크가 있는 페이지는 쿠팡 파트너스 활동의 일환으로 일정액의 수수료를 제공받습니다.')
    A('- 결합 가능 여부·할인 금액은 통신사 공식 안내 기준이며, 요금제 단위 결합 여부는 가입 전 사업자 확인이 필요합니다. 알뜰픽은 통신사·플랫폼과 제휴 관계가 없습니다.')
    A('- 네이버 검색 등록·서치어드바이저는 운영자가 직접 관리합니다.')
    A('')
    txt = '\n'.join(lines)
    (ROOT / 'llms.txt').write_text(txt, encoding='utf-8')
    return len(txt)


SLUGS_NAME = {v: k for k, v in SLUGS.items()}



# =====================================================================
# sitemap.xml — 기존 URL 100% 보존 + 신규 URL 전수 반영
# =====================================================================
def update_sitemap(extra_locs):
    sm = ROOT / 'sitemap.xml'
    old = sm.read_text(encoding='utf-8') if sm.exists() else ''
    locs = re.findall(r'<loc>(.*?)</loc>', old)
    ordered, seen = [], set()
    for loc in locs:
        if loc not in seen:
            ordered.append(loc); seen.add(loc)
    for loc in extra_locs:
        if loc not in seen:
            ordered.append(loc); seen.add(loc)
    # 홈 → 인터넷 결합 → 통신사 → 가이드 → 나머지 순으로 정렬(기존 순서 최대한 유지)
    head_order = [BASE, f'{BASE}combine/', f'{BASE}combine/uplus/', f'{BASE}combine/skb/', f'{BASE}combine/kt/',
                  f'{BASE}carriers/', f'{BASE}guide/']
    head = [u for u in head_order if u in seen]
    carrier_detail = [u for u in ordered if u.startswith(f'{BASE}carriers/') and u != f'{BASE}carriers/']
    guide_detail = [u for u in ordered if u.startswith(f'{BASE}guide/') and u != f'{BASE}guide/']
    mid = [u for u in ordered if u not in head and u not in carrier_detail and u not in guide_detail]
    final = head + [u for u in mid if not u.startswith(f'{BASE}carriers/')] + carrier_detail + guide_detail
    # 위 mid에 carriers/guide 이외 기존 페이지(skt 등)가 원래 순서대로 들어가고, carriers·guide 상세는 뒤에 모인다
    body = []
    for loc in final:
        if loc == BASE:
            pr, cf = '1.0', 'daily'
        elif loc.rstrip('/').endswith('/combine'):
            pr, cf = '0.9', 'daily'
        elif loc.rstrip('/').endswith('/guide'):
            pr, cf = '0.9', 'weekly'
        elif loc.rstrip('/').endswith('/carriers'):
            pr, cf = '0.9', 'daily'
        elif loc.startswith(f'{BASE}carriers/') or loc.startswith(f'{BASE}guide/'):
            pr, cf = '0.7', 'weekly'
        elif '/combine/' in loc:
            pr, cf = '0.8', 'daily'
        else:
            pr, cf = '0.8', 'daily'
        body.append(f'  <url>\n    <loc>{loc}</loc>\n    <lastmod>{GEN_DATE}</lastmod>\n    <changefreq>{cf}</changefreq>\n    <priority>{pr}</priority>\n  </url>\n')
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(body) + '</urlset>\n'
    sm.write_text(xml, encoding='utf-8')
    return final


# =====================================================================
# 검증
# =====================================================================
FORBIDDEN = ['pyungyo', '평생요금제닷컴', 'CC BY', '.share-btn', 'data-share']
GA_IDS = ['G-CRRJ5RSWRH', 'G-7VG4YD7SJX']


def validate(files):
    problems = []
    for fp in files:
        t = fp.read_text(encoding='utf-8')
        rel = str(fp.relative_to(ROOT))
        for gid in GA_IDS:
            if gid not in t:
                problems.append((rel, f'GA4 missing {gid}'))
        if 'abacus.jasoncameron.dev' not in t or "p.get('noview') === '1'" not in t:
            problems.append((rel, 'Abacus/noview exclusion missing'))
        if 'apTrackClick' not in t or 'clk-' not in t:
            problems.append((rel, 'click tracking missing'))
        if rel != 'index.html' and 'data-ap-clk' not in t:
            problems.append((rel, 'internal CTA click attribute missing'))
        for k in FORBIDDEN:
            if k in t:
                problems.append((rel, f'forbidden {k}'))
        if t.count('<html') != 1 or not t.rstrip().endswith('</html>'):
            problems.append((rel, 'html structure'))
        if rel == 'index.html':
            continue  # 메인 앱은 자체 JSON-LD 구조(WebApplication)를 유지한다
        # JSON-LD parse
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)
        if not m:
            problems.append((rel, 'JSON-LD missing'))
        else:
            try:
                ld = json.loads(m.group(1))
                types = {n.get('@type') for n in ld.get('@graph', [])}
                if 'BreadcrumbList' not in types or 'FAQPage' not in types:
                    problems.append((rel, f'JSON-LD graph types {types}'))
            except Exception as e:
                problems.append((rel, f'JSON-LD parse error: {e}'))
        if '<link rel="canonical"' not in t or 'og:image' not in t or 'summary_large_image' not in t:
            problems.append((rel, 'meta missing'))
    return problems


def main():
    written = []
    # 1) 통신사 개별 페이지 45
    carrier_urls = []
    for ci in range(len(CARRIERS)):
        slug = SLUG_BY_IDX[ci]
        out = build_carrier_page(ci)
        fp = ROOT / 'carriers' / slug / 'index.html'
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(out, encoding='utf-8')
        written.append(fp)
        carrier_urls.append(f'{BASE}carriers/{slug}/')
    print(f'carrier pages: {len(carrier_urls)}')

    # 2) 통신사 허브
    hub = build_carriers_hub()
    hub_fp = ROOT / 'carriers' / 'index.html'
    hub_fp.write_text(hub, encoding='utf-8')
    written.append(hub_fp)
    for slug in SLUG_BY_IDX:
        assert f'href="{slug}/"' in hub, f'hub link missing {slug}'

    # 3) 가이드 10종 (기존 5종 + 롱테일 비교 가이드 5종, 2026-12-25)
    guides = [
        ('guide', build_guide_hub),
        ('guide/best-2026-12', build_guide_best),
        ('guide/lifetime-vs-promo', build_guide_lifetime),
        ('guide/unlimited-plans', build_guide_unlimited),
        ('guide/budget-under-10k', build_guide_under10k),
        ('guide/phone-plus-mvno', build_guide_phone),
        ('guide/dual-sim', build_guide_dualsim),
        ('guide/senior-plans', build_guide_senior),
        ('guide/data-10gb', build_guide_data10),
        ('guide/data-100gb', build_guide_data100),
        ('guide/5g-mvno', build_guide_5g),
        ('guide/call-only', build_guide_callonly),
        ('guide/under-20k', build_guide_under20k),
        ('guide/internet-bundle', build_guide_bundle),
        ('guide/self-activation', build_guide_activation),
    ]
    guide_urls = []
    for gslug, fn in guides:
        out = fn()
        fp = ROOT / gslug / 'index.html'
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(out, encoding='utf-8')
        written.append(fp)
        guide_urls.append(f'{BASE}{gslug}/')
    print(f'guide pages: {len(guide_urls)}')

    # 4) sitemap
    final = update_sitemap(carrier_urls + guide_urls)
    # XML 파싱 검증
    tree = ET.parse(ROOT / 'sitemap.xml')
    ns = {'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
    xml_locs = [e.text for e in tree.getroot().findall('sm:url/sm:loc', ns)]
    assert xml_locs == final and len(xml_locs) == len(set(xml_locs))
    for u in carrier_urls + guide_urls + [f'{BASE}carriers/']:
        assert u in xml_locs, u
    print(f'sitemap urls: {len(xml_locs)}')

    # 4-1) llms.txt — 사이트 요약(핵심 섹션 URL·데이터 범위·FAQ·주의사항). 매일 자동 재생성
    llms_len = build_llms_txt(xml_locs)
    llms_txt = (ROOT / 'llms.txt').read_text(encoding='utf-8')
    assert llms_txt.startswith('# 알뜰픽') and f'{BASE}guide/unlimited-plans/' in llms_txt
    for gslug, _ in guides:
        assert f'{BASE}{gslug}/' in llms_txt, gslug
    print(f'llms.txt: {llms_len:,} chars · {llms_txt.count(chr(10)) + 1} lines')

    # 5) 검증(신규 페이지 + 허브 + index.html)
    files = written + [ROOT / 'index.html']
    problems = validate(files)
    if problems:
        for p in problems[:40]:
            print('PROBLEM', p)
        raise SystemExit(1)
    print('validation: OK — GA4 2종·Abacus·금지어·JSON-LD·canonical/OG 누락 0건')


if __name__ == '__main__':
    main()
