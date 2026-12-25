#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
알뜰픽(altteul-pick.github.io) 정적 SEO 랜딩 재생성 스크립트 (2026-12-26)
  · index.html의 const DATA(현행 5,109건·45개사)를 읽어
    1) 기존 27개 키워드 랜딩 페이지를 최신 수치로 다시 만들고
    2) 인터넷 결합 SEO 랜딩(/combine/, /combine/skb/, /combine/uplus/, /combine/kt/)을 새로 만든다.
  · 각 페이지: 자기 canonical, title(건수 포함), description(실제 수치), og:image,
    twitter:card=summary_large_image, JSON-LD @graph(WebPage+BreadcrumbList+ItemList+FAQPage),
    정적 본문(요약·표·FAQ), /combine/ 교차 내부 링크, about/privacy/sitemap 푸터,
    GA4 2종(G-CRRJ5RSWRH · G-7VG4YD7SJX, ?noview=1·?notrack·pick_notrack·ga_disable·봇 제외).
  · sitemap.xml(기존 URL 100% 보존 + combine 4개 추가, lastmod 2026-12-26)와
    index.html의 검색어별 최저가(seo-nav) 링크도 함께 갱신한다.
  · 재실행: python3 scripts/gen_combine_seo.py
"""
import json, pathlib, html, re
from collections import Counter
from datetime import datetime, timedelta, timezone

SCRIPTS = pathlib.Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
BASE = 'https://altteul-pick.github.io/'
LASTMOD = '2026-12-26'
DATADATE = '2026-12-26'
ASOF = '2026-12-26 04:30 KST'
COMB_DATE = '2026-12-24'  # 인터넷 결합 공식 안내 확인일(재확인 전까지 유지)
# sitemap.xml <lastmod> — 스크립트를 실제로 재생성한 날짜(KST). 매일 04:30 자동 갱신 때도 그날 날짜로 자동 반영된다.
GEN_DATE = (datetime.now(timezone.utc) + timedelta(hours=9)).strftime('%Y-%m-%d')

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='14' fill='%232563EB'/%3E"
           "%3Ctext x='32' y='45' font-size='34' font-weight='800' font-family='sans-serif' "
           "fill='%23ffffff' text-anchor='middle'%3E%EC%95%8C%3C/text%3E%3C/svg%3E")

CSS = (SCRIPTS / 'landing.css').read_text(encoding='utf-8').strip()

GA_SNIPPET = """<script>
(function(){
  try {
    var p = new URLSearchParams(location.search);
    if (p.get('noview') === '1' || location.search.indexOf('notrack') !== -1) { localStorage.setItem('pick_notrack', '1'); localStorage.setItem('ga_disable', '1'); }
    if (localStorage.getItem('pick_notrack') === '1') return;
    if (localStorage.getItem('ga_disable') === '1') return;
    if (navigator.webdriver) return;
    if (/HeadlessChrome|PhantomJS|Playwright|Puppeteer/i.test(navigator.userAgent || '')) return;
  } catch (e) {}
  window.dataLayer = window.dataLayer || [];
  function gtag(){ dataLayer.push(arguments); }
  window.gtag = gtag;
  gtag('js', new Date());
  gtag('config', 'G-CRRJ5RSWRH');
  gtag('config', 'G-7VG4YD7SJX');
  var s = document.createElement('script');
  s.async = true;
  s.src = 'https://www.googletagmanager.com/gtag/js?id=G-CRRJ5RSWRH';
  document.head.appendChild(s);
})();
</script>"""

# 무료 카운터 Abacus — GA4와 병행, 누적·일별 조회수/순방문자. ?notrack·?noview=1·봇·비운영 호스트 제외
ABACUS_SNIPPET = """<script>
(function(){
  try {
    var NS = 'altteul-pick.github.io';
    var search = location.search || '';
    var params = new URLSearchParams(search);
    if (search.indexOf('notrack') !== -1 || params.get('noview') === '1') {
      try { localStorage.setItem('pick_notrack', '1'); } catch (e) {}
      try { localStorage.setItem('ga_disable', '1'); } catch (e) {}
    }
    try {
      if (localStorage.getItem('pick_notrack') === '1') return;
      if (localStorage.getItem('ga_disable') === '1') return;
    } catch (e) {}
    if (navigator.webdriver) return;
    var ua = navigator.userAgent || '';
    if (/bot|crawl|spider|slurp|headless|phantomjs|playwright|puppeteer|facebookexternalhit|kakaotalk-scrap|bingpreview|yeti|daumoa|googlebot/i.test(ua)) return;
    var proto = location.protocol;
    if (proto !== 'https:' && proto !== 'http:') return;
    var host = location.hostname || '';
    if (!host || host === 'localhost' || host === '127.0.0.1' || host === '0.0.0.0' || host === '::1' || host === '[::1]') return;
    if (host !== NS && host !== 'www.' + NS) return;
    var base = 'https://abacus.jasoncameron.dev/hit/' + NS + '/';
    var kst = new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);
    function ping(key) {
      try { fetch(base + key, { cache: 'no-store', keepalive: true }).catch(function(){}); } catch (e) {}
    }
    ping('total');
    ping('day-' + kst);
    try {
      if (localStorage.getItem('altteul_uv_date') !== kst) {
        localStorage.setItem('altteul_uv_date', kst);
        ping('uv-' + kst);
      }
      if (localStorage.getItem('altteul_uv_ever') !== '1') {
        localStorage.setItem('altteul_uv_ever', '1');
        ping('uv-total');
      }
    } catch (e) {}
  } catch (e) {}
})();
</script>"""

# 클릭 이벤트 계측 — 조회수 Abacus와 같은 제외 조건(?notrack·?noview=1·pick_notrack·ga_disable·
# navigator.webdriver·봇 UA·비운영 호스트)을 그대로 재사용하는 가벼운 apTrackClick(kind) 헬퍼.
#   Abacus 키: clk-coupang-total / clk-coupang-YYYY-MM-DD, clk-apply-*, clk-combine-*, clk-guide-total
#   GA4 이벤트: ap_click_coupang / ap_click_apply / ap_click_combine / ap_click_guide (gtag가 허용된 방문에서만)
#   정적 페이지는 data-ap-clk="coupang|apply|combine|guide" 속성으로 연결한다.
AP_CLICK_SNIPPET = """<script>
(function(){
  function apClickExcluded(){
    try {
      var search = location.search || '';
      var params = new URLSearchParams(search);
      if (search.indexOf('notrack') !== -1 || params.get('noview') === '1') {
        try { localStorage.setItem('pick_notrack', '1'); } catch (e) {}
        try { localStorage.setItem('ga_disable', '1'); } catch (e) {}
      }
      if (localStorage.getItem('pick_notrack') === '1') return true;
      if (localStorage.getItem('ga_disable') === '1') return true;
    } catch (e) {}
    if (navigator.webdriver) return true;
    var ua = navigator.userAgent || '';
    if (/bot|crawl|spider|slurp|headless|phantomjs|playwright|puppeteer|facebookexternalhit|kakaotalk-scrap|bingpreview|yeti|daumoa|googlebot/i.test(ua)) return true;
    var proto = location.protocol;
    if (proto !== 'https:' && proto !== 'http:') return true;
    var host = location.hostname || '';
    if (!host || host === 'localhost' || host === '127.0.0.1' || host === '0.0.0.0' || host === '::1' || host === '[::1]') return true;
    if (host !== 'altteul-pick.github.io' && host !== 'www.altteul-pick.github.io') return true;
    return false;
  }
  window.apTrackClick = function(kind){
    try {
      if (!kind) return;
      if (apClickExcluded()) return;
      var NS = 'altteul-pick.github.io';
      var base = 'https://abacus.jasoncameron.dev/hit/' + NS + '/';
      var kst = new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);
      function ping(key) {
        try { fetch(base + key, { cache: 'no-store', keepalive: true }).catch(function(){}); } catch (e) {}
      }
      ping('clk-' + kind + '-total');
      if (kind !== 'guide') ping('clk-' + kind + '-' + kst);
      if (typeof window.gtag === 'function') {
        try { window.gtag('event', 'ap_click_' + kind, { event_category: 'click', event_label: kind }); } catch (e) {}
      }
    } catch (e) {}
  };
  document.addEventListener('click', function(e){
    var t = e.target;
    var el = t && t.closest ? t.closest('[data-ap-clk]') : null;
    if (!el) return;
    var kind = el.getAttribute('data-ap-clk');
    if (kind === 'coupang' || kind === 'apply' || kind === 'combine' || kind === 'guide') window.apTrackClick(kind);
  });
})();
</script>"""

# ---------------- data ----------------
src_main = (ROOT / 'index.html').read_text(encoding='utf-8')
_i = src_main.index('const DATA = ')
_j = src_main.index(';\n</script>', _i)
DATA = json.loads(src_main[_i + len('const DATA = '):_j])
ROWS = DATA['rows']; CARRIERS = DATA['carriers']; QOS = DATA['qos']; OPTS = DATA['opts']; EVT_T = DATA['evtT']
NET_NAMES = ['SKT망', 'KT망', 'LG U+망']
NET_CLS = ['skt', 'kt', 'lgu']
TECH = ['LTE', '5G', '']
N_ALL = len(ROWS); N_CAR = len(CARRIERS); MIN_ALL = min(r[10] for r in ROWS)

def esc(s):
    return html.escape(str(s), quote=True)


def won(n):
    return f"{int(n):,}"


def total_for(r, m=12):
    pm, p, reg = r[11], r[10], r[12]
    if pm == -1 or pm == 0 or pm >= m:
        s = p * m
    else:
        s = p * pm + reg * (m - pm)
    if r[19] > 0:
        s += r[19]
    return s


def disc(r):
    """(badge, detail, kind)  kind: 'life' | 'disc' | ''"""
    pm, p, reg = r[11], r[10], r[12]
    if pm == -1:
        if reg > p:
            return ('평생할인', '평생 이 가격', 'life')
        return ('', '정가', '')
    if pm == 0:
        if reg > p:
            return ('', f"기간 미표기 할인 · 정가 {won(reg)}원", 'disc')
        return ('', '할인 없음', '')
    if reg > p:
        return (f"{pm}개월 할인", f"{pm}개월 후 정가 {won(reg)}원", 'disc')
    return ('', '할인 없음', '')


def sortkey(r):
    return (r[10], -r[5], r[0], r[3])


def primary_link(r):
    if r[21]:
        return r[21][0][1]
    return r[17]


def opt_has(r, bit):
    return any((OPTS[o][2] & bit) for o in (r[24] or []))


def is_life(r):
    return r[11] == -1 and r[12] > r[10]



def stats_for(p):
    rows = sorted([r for r in ROWS if p['filt'](r)], key=sortkey)
    return rows


def sub_for(p, rows):
    if p.get('carriers'):
        return f"{len({r[0] for r in rows})}개사 · {len(rows):,}개 요금제"
    if p['slug'] == 'free':
        return f"{len(rows):,}개 · 모두 0원"
    return f"{len(rows):,}개 · 최저 {won(rows[0][10])}원~"


def top3_txt(rows):
    cnt = Counter(r[0] for r in rows)
    ids = sorted(cnt, key=lambda c: (-cnt[c], CARRIERS[c]))[:3]
    return ', '.join(f"{CARRIERS[c]}({cnt[c]:,}개)" for c in ids)


def life_txt(rows):
    lr = [r for r in rows if is_life(r)]
    if not lr:
        return ''
    lb = lr[0]
    return (f" 이 중 평생할인 요금제는 {len(lr):,}개이고, 가장 싼 평생할인 요금제는 "
            f"{CARRIERS[lb[0]]} {lb[3]} 월 {won(lb[10])}원입니다.")



GENERIC_TAIL = ("표의 <b>현재 월 요금</b>은 통신사가 표시한 할인가(페이백 미반영)이고, <b>12개월 총액</b>은 할인 기간은 현재 월 요금, "
                "할인 종료 후는 정가로 합산해 확인된 유심비(1회)를 더한 값입니다. 조건을 더 좁혀 보려면 "
                "<a href=\"../\">알뜰픽 메인 앱</a>에서 망·통신사·QoS·기간별로 비교하세요.")


def intro_for(slug, rows, ncar):
    n = len(rows); best = rows[0]; bc = CARRIERS[best[0]]
    t3 = top3_txt(rows)
    best_txt = f"{bc} {best[3]}({best[4]}) 현재 월 {won(best[10])}원"

    if slug == 'free':
        pmc = Counter(r[11] for r in rows)
        usim0 = sum(1 for r in rows if r[19] == 0)
        usim_paid = sorted({r[19] for r in rows if r[19] > 0})
        usim_unknown = sum(1 for r in rows if r[19] < 0)
        maxd = max(rows, key=lambda r: (r[5], -r[10]))
        n_keep0 = sum(1 for r in rows if not (r[12] > r[10]))
        n_m0 = sum(1 for r in rows if r[11] == 0 and r[12] > r[10])
        p1 = (f"현재 월 요금이 0원인 알뜰폰 요금제 {n}개를 정리했습니다. 참여 통신사는 {ncar}개사이고 요금제가 많은 통신사는 {t3} 순입니다. "
              f"데이터가 가장 많은 0원 요금제는 {CARRIERS[maxd[0]]} {maxd[3]}({maxd[4]}, 통화 {maxd[7]})입니다. "
              f"{n}개 중 6~7개월 한정 할인이 {pmc.get(6, 0) + pmc.get(7, 0)}개(6개월 {pmc.get(6, 0)}개·7개월 {pmc.get(7, 0)}개), "
              f"기간 미표기 할인이 {n_m0}개이고, 선불·데이터쉐어링 등 정가도 0원인 요금제가 {n_keep0}개입니다. "
              f"할인형은 할인 기간이 끝나면 정가로 전환됩니다.")
        p2 = (f"0원 요금제 중 유심비 무료는 {usim0}개이고, 유심비 {', '.join(won(x) + '원' for x in usim_paid)}이 별도인 요금제가 "
              f"{sum(1 for r in rows if r[19] > 0)}개, 유심비 미확인 {usim_unknown}개입니다. "
              "표의 <b>현재 월 요금</b>은 통신사가 표시한 할인가(페이백 미반영)이고, <b>12개월 총액</b>은 할인 기간은 현재 월 요금, "
              "할인 종료 후는 정가로 합산해 확인된 유심비(1회)를 더한 값입니다. 조건을 더 좁혀 보려면 "
              "<a href=\"../\">알뜰픽 메인 앱</a>에서 망·통신사·QoS·기간별로 비교하세요.")
        return f'<p>{esc(p1)}</p><p>{p2}</p>'
    if slug == 'usim-free':
        usim0 = sum(1 for r in rows if r[19] == 0)
        evt_only = n - usim0
        p1 = (f"유심비 0원 또는 유심·eSIM 무료 이벤트가 확인된 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다.{life_txt(rows)}")
        p2 = (f"유심비는 보통 가입할 때 한 번만 내는 비용이라 월 요금이 비슷하다면 유심 무료 요금제가 유리합니다. "
              f"이 페이지의 {n:,}개 중 유심비 0원으로 확인된 요금제는 {usim0:,}개이고, 나머지 {evt_only:,}개는 유심·eSIM 무료 이벤트가 있는 상품입니다. "
              + GENERIC_TAIL)
    elif slug == 'esim':
        nfree = sum(1 for r in rows if '무료' in r[3])
        p1 = (f"eSIM 무료 등 eSIM 지원이 표기된 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다. "
              f"이 중 {nfree:,}개가 요금제명에 eSIM 무료를 표기하고 있습니다.")
        p2 = ("eSIM은 유심 칩을 따로 받지 않고 QR 코드·앱으로 개통하는 디지털 유심입니다. 이 목록은 요금제명에 eSIM이 표기된 상품만 모았으며, "
              "실제 eSIM 개통 가능 여부와 유심비·개통비는 가입 전 각 통신사 공식 채널에서 확인하세요. " + GENERIC_TAIL)
    elif slug == 'payback':
        nzero = sum(1 for r in rows if r[15] == 0)
        note = best[14] or ''
        per = f"페이백 체감 {won(best[15])}원" if best[15] >= 0 else "페이백"
        p1 = (f"네이버페이·상품권 등 페이백 혜택이 있는 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {bc} {best[3]} 현재 월 {won(best[10])}원 · {per}"
              + (f"({note})" if note else '') + f"입니다. 페이백 체감가가 0원인 요금제는 {nzero:,}개입니다.{life_txt(rows)}")
        p2 = ("이 페이지의 ‘페이백 체감가’는 네이버페이·상품권 등 페이백을 월 요금에서 뺀 참고 금액으로 실제 청구서 금액과 다릅니다. "
              "페이백 지급 조건(가입 기간 유지·지급 시점)은 통신사마다 다르며, ‘12개월 총액’에도 페이백은 반영하지 않았습니다. "
              + GENERIC_TAIL)
    elif slug == 'millie':
        p1 = (f"밀리의서재 구독이 포함된(요금제명·혜택에 밀리의서재가 표기된) 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다.{life_txt(rows)}")
        p2 = ("밀리의서재는 전자책 구독 서비스로, 이 목록은 요금제명·혜택 문구에 밀리의서재가 표기된 상품만 모았습니다. "
              "같은 밀리의서재 요금제라도 구독 제공 기간과 할인 기간·가입 조건이 다르므로 가입 전 각 통신사 공식 채널에서 확인하세요. " + GENERIC_TAIL)
    elif slug == 'genie':
        p1 = (f"지니뮤직 구독이 포함된(요금제명·혜택에 지니뮤직이 표기된) 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다.{life_txt(rows)}")
        p2 = ("지니뮤직은 음악 스트리밍 구독 서비스로, 이 목록은 요금제명·혜택 문구에 지니뮤직이 표기된 상품만 모았습니다. "
              "지니뮤직 제공 기간과 할인 종료 후 정가가 통신사마다 다르므로 가입 전 각 통신사 공식 채널에서 확인하세요. " + GENERIC_TAIL)
    elif slug == 'ott':
        bc2 = brand_counts(rows, 8)
        btxt = ', '.join(f"{k}({v}개)" for k, v in bc2.most_common(5))
        p1 = (f"웨이브·왓챠·넷플릭스·티빙·디즈니+ 등 OTT·유튜브 제휴가 있는 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다.{life_txt(rows)}")
        p2 = (f"이 페이지 {n:,}개에 포함된 OTT는 {btxt} 순입니다. OTT 제휴 요금제는 통신사 요금제를 쓰면 OTT 구독이 무료 또는 할인되는 상품이며, "
              "OTT 종류와 제공 기간이 다르므로 가입 전 각 통신사 공식 채널에서 확인하세요. " + GENERIC_TAIL)
    elif slug == 'convenience':
        bc2 = brand_counts(rows, 16)
        btxt = ', '.join(f"{k}({v:,}개)" for k, v in bc2.most_common(5))
        p1 = (f"이마트24·메가커피·CU·스타벅스·GS25·KFC 등 편의점·카페 제휴 혜택이 있는 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다.{life_txt(rows)}")
        p2 = (f"이 페이지 {n:,}개에 포함된 브랜드는 {btxt} 순입니다. 편의점·카페 혜택은 요금제명·혜택 문구에 해당 브랜드가 표기된 상품을 모은 것으로, "
              "지급 방식(상품권·포인트·할인권)과 지급 기간·조건은 통신사마다 다르므로 가입 전 확인하세요. " + GENERIC_TAIL)
    elif slug == '10mbps':
        qc = Counter(QOS[r[6]] if r[6] >= 0 else 'none' for r in ROWS)
        dd = Counter(r[5] for r in rows)
        dparts = '·'.join(f"{int(k):,}GB {dd[k]}개" for k in sorted(dd) if k < 9999)
        n5g10 = sum(1 for r in rows if r[2] == 1)
        p1 = (f"데이터를 다 쓴 뒤에도 10Mbps 속도로 계속 쓸 수 있는 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다.{life_txt(rows)}")
        p2 = (f"알뜰픽 데이터 기준 QoS 요금제는 1Mbps {qc['1Mbps']:,}개, 3Mbps {qc['3Mbps']:,}개, 5Mbps {qc['5Mbps']:,}개, 10Mbps {qc['10Mbps']:,}개입니다. "
              f"10Mbps 요금제 {n:,}개 중 {n5g10:,}개가 5G이고, 데이터는 {dparts} 순으로 고용량 상품이 대부분입니다. "
              "10Mbps는 5Mbps보다 2배, 1Mbps보다 10배 빠른 속도로 데이터 소진 후에도 영상 시청·웹서핑이 쾌적합니다. "
              "‘차단·과금’ 요금제는 이 표에 포함되지 않습니다. " + GENERIC_TAIL)
    elif slug == '180gb':
        n10 = sum(1 for r in rows if r[6] >= 0 and QOS[r[6]] == '10Mbps')
        qc180 = Counter(QOS[r[6]] if r[6] >= 0 else 'none' for r in rows)
        n5g = sum(1 for r in rows if r[2] == 1)
        nother = n - qc180['10Mbps'] - qc180['5Mbps']
        p1 = (f"월 180GB 데이터를 제공하는(요금제명·데이터 표기에 180G·180GB가 포함된 상품 포함) 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다.{life_txt(rows)}")
        p2 = (f"이 페이지 {n:,}개 중 QoS 10Mbps가 붙은 180GB+10Mbps 요금제는 {n10:,}개이고, 5G 요금제는 {n5g:,}개입니다. "
              f"QoS별로는 10Mbps {qc180['10Mbps']:,}개·5Mbps {qc180['5Mbps']:,}개·기타 {nother:,}개 순입니다. "
              "180GB는 하루 약 6GB로 영상을 매일 봐도 무리 없는 고용량이라 가성비 기준으로 많이 찾는 용량입니다. "
              "데이터 소진 후 속도(QoS)와 차단 여부는 요금제마다 다르므로 함께 확인하세요. " + GENERIC_TAIL)
    elif slug in ('1mbps', '3mbps', '5mbps'):
        q = slug.replace('mbps', 'Mbps')
        qc = Counter(QOS[r[6]] if r[6] >= 0 else 'none' for r in ROWS)
        p1 = (f"데이터를 다 쓴 뒤에도 {q} 속도로 계속 쓸 수 있는 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다.{life_txt(rows)}")
        if slug == '1mbps':
            p2 = (f"1Mbps는 알뜰폰 QoS 요금제 중 가장 많은 유형({qc['1Mbps']:,}개)이고, 3Mbps {qc['3Mbps']:,}개·5Mbps {qc['5Mbps']:,}개가 뒤를 잇습니다. "
                  "1Mbps는 메신저·지도·음악 스트리밍·저화질 영상에 적합하고, 동영상을 자주 본다면 3Mbps·5Mbps가 더 쾌적합니다. "
                  "‘차단·과금’ 요금제는 이 표에 포함되지 않습니다. " + GENERIC_TAIL)
        elif slug == '3mbps':
            p2 = (f"알뜰픽 데이터 기준 QoS 요금제는 1Mbps {qc['1Mbps']:,}개, 3Mbps {qc['3Mbps']:,}개, 5Mbps {qc['5Mbps']:,}개입니다. "
                  "3Mbps는 1Mbps보다 빨라 웹서핑·저화질 동영상에 더 쾌적하고, 5Mbps보다 요금이 낮은 상품이 많습니다. "
                  "‘차단·과금’ 요금제는 이 표에 포함되지 않습니다. " + GENERIC_TAIL)
        else:
            p2 = (f"알뜰픽 데이터 기준 QoS 요금제는 1Mbps {qc['1Mbps']:,}개, 3Mbps {qc['3Mbps']:,}개, 5Mbps {qc['5Mbps']:,}개입니다. "
                  "5Mbps는 알뜰폰 QoS 중 가장 빠른 일반 속도로 동영상 시청에도 무리 없이 쓸 수 있습니다. "
                  "‘차단·과금’ 요금제는 이 표에 포함되지 않습니다. " + GENERIC_TAIL)
    elif slug == '5g':
        qc = Counter(QOS[r[6]] if r[6] >= 0 else 'none' for r in ROWS)
        n_lte = sum(1 for r in ROWS if r[2] == 0)
        p1 = (f"5G 기술이 표기된 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다.{life_txt(rows)}")
        p2 = (f"알뜰픽 데이터 기준 5G 요금제는 {n:,}개, LTE 요금제는 {n_lte:,}개입니다. 5G 요금제는 데이터가 많은 상품이 많고, "
              "LTE 요금제는 월 0원부터 시작하는 저가 상품이 많습니다. 같은 5G라도 QoS(1Mbps·3Mbps·5Mbps·10Mbps)와 통화 제공량이 다르므로 함께 확인하세요. "
              + GENERIC_TAIL)
    elif slug == 'lte':
        n_5g = sum(1 for r in ROWS if r[2] == 1)
        n_zero = sum(1 for r in rows if r[10] == 0)
        p1 = (f"LTE 기술이 표기된 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다.{life_txt(rows)}")
        p2 = (f"알뜰픽 데이터 기준 LTE 요금제는 {n:,}개로 5G({n_5g:,}개)보다 많고, 월 0원 요금제 {n_zero:,}개를 포함해 저가 상품이 많습니다. "
              "같은 LTE라도 QoS와 통화 제공량이 다르므로 함께 확인하세요. " + GENERIC_TAIL)
    elif slug == 'unlimited-call':
        n_paid = sum(1 for r in ROWS if not r[9])
        p1 = (f"음성 통화가 무제한인 알뜰폰 요금제 {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다.{life_txt(rows)}")
        p2 = (f"이 페이지에는 통화가 무제한인 요금제 {n:,}개만 모았고, 통화가 분 단위로 유료인 요금제 {n_paid:,}개는 제외했습니다. "
              "통화 무제한이라도 데이터 제공량과 QoS(1Mbps·3Mbps·5Mbps 등)는 요금제마다 다르므로 함께 확인하세요. " + GENERIC_TAIL)
    else:
        cfg = PAGE_BY_SLUG[slug]
        p1 = (f"{cfg['label']} {n:,}개를 현재 월 요금이 낮은 순서로 정리했습니다. "
              f"{ncar}개 통신사가 참여하며, 요금제가 많은 통신사는 {t3} 순입니다. 가장 싼 요금제는 {best_txt}입니다.{life_txt(rows)}")
        p2 = ("이 목록은 알뜰픽이 수집한 요금제 가운데 해당 조건을 충족하는 상품만 모았습니다. 같은 가격이면 데이터가 많은 순서이고, "
              "‘12개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함합니다. " + GENERIC_TAIL)
    # escape text part but keep <b>, <a> — build safe html by escaping segments
    return f'<p>{esc(p1)}</p><p>{rich(p2)}</p>'



def rich(text):
    """escape plain text but allow only our own <b> and <a href="../"> tags"""
    t = esc(text)
    t = t.replace('&lt;b&gt;', '<b>').replace('&lt;/b&gt;', '</b>')
    t = t.replace('&lt;a href=&quot;../&quot;&gt;', '<a href="../">').replace('&lt;/a&gt;', '</a>')
    return t


def brand_counts(rows, mask):
    c = Counter()
    for r in rows:
        seen = set()
        for o in r[24] or []:
            if OPTS[o][2] & mask and OPTS[o][1] not in seen:
                c[OPTS[o][1]] += 1
                seen.add(OPTS[o][1])
    return c


def faq_for(cfg, rows, ncar):
    """실제 구매자가 검색할 법한 자연스러운 질문 3~4개. 화면 FAQ와 JSON-LD FAQPage가 같은 목록을 쓴다."""
    slug = cfg['slug']; n = len(rows)
    best = rows[0]; bc = CARRIERS[best[0]]
    _, detail, _ = disc(best)
    life = [r for r in rows if is_life(r)]
    disc_rows = [r for r in rows if r[11] > 0 and r[12] > r[10]]

    def after_txt(r):
        pm, p0, reg = r[11], r[10], r[12]
        if pm == -1:
            return '평생' if reg > p0 else '정가'
        if pm > 0 and reg > p0:
            return f'{pm}개월 뒤 {won(reg)}원'
        if pm == 0 and reg > p0:
            return f'기간 미표기 할인 · 정가 {won(reg)}원'
        return '정가'

    def best_line():
        return f"{bc} {best[3]} 월 {won(best[10])}원입니다. {best[4]} · 통화 {best[7]} · {detail} ({LASTMOD} 기준)."

    qa = []
    if slug == 'free':
        maxd = max(rows, key=lambda r: (r[5], -r[10]))
        disc0 = [r for r in rows if r[12] > r[10]]
        keep0 = n - len(disc0)
        n67 = sum(1 for r in disc0 if r[11] in (6, 7))
        nm0 = sum(1 for r in disc0 if r[11] == 0)
        usim0 = sum(1 for r in rows if r[19] == 0)
        npaid = sum(1 for r in rows if r[19] > 0)
        nunk = sum(1 for r in rows if r[19] < 0)
        qa.append(("0원 알뜰폰 요금제, 진짜 공짜인가요?",
                   f"이 페이지 0원 요금제 {n}개 중 {n67}개는 6~7개월 할인 뒤 정가로 오르고, 기간 미표기 할인 {nm0}개·선불·데이터쉐어링 등 정가도 0원인 요금제 {keep0}개가 있습니다. 할인형은 ‘N개월 후 정가’와 ‘12개월 총액’을 함께 확인하세요."))
        qa.append(("0원 요금제 중 데이터가 가장 많은 건?",
                   f"{CARRIERS[maxd[0]]} {maxd[3]}({maxd[4]}, 통화 {maxd[7]})로 월 0원입니다. 할인 기간이 끝나면 {after_txt(maxd)}입니다."))
        qa.append(("0원 요금제는 유심비도 0원인가요?",
                   f"{n}개 중 유심비 무료는 {usim0}개, 유심비가 별도인 요금제는 {npaid}개, 미확인은 {nunk}개입니다. 12개월 총액에는 확인된 유심비(1회)가 포함됩니다."))
        return qa

    if slug == 'usim-free':
        usim0 = sum(1 for r in rows if r[19] == 0)
        qa.append(("유심 무료 알뜰폰, 가장 싼 곳은?", best_line()))
        qa.append(("유심비 0원 요금제는 몇 개인가요?",
                   f"유심 무료 요금제 {n:,}개 중 유심비 0원으로 확인된 건 {usim0:,}개, 나머지 {n - usim0:,}개는 유심·eSIM 무료 이벤트가 있는 상품입니다."))
        qa.append(("유심 무료와 eSIM 무료는 뭐가 다른가요?",
                   "유심은 배송·매장에서 받는 칩이고, eSIM은 QR·앱으로 내려받는 디지털 유심입니다. 이 페이지에는 둘 다 포함했고, eSIM이 표기된 요금제는 eSIM 페이지에서 따로 볼 수 있습니다."))
        if life:
            qa.append(("유심 무료 평생요금제도 있나요?",
                       f"네, 평생할인 요금제가 {len(life):,}개 있습니다. 가장 싼 평생요금제는 {CARRIERS[life[0][0]]} {life[0][3]} 월 {won(life[0][10])}원입니다."))
        return qa

    if slug == 'esim':
        nfree = sum(1 for r in rows if '무료' in r[3])
        qa.append(("eSIM 알뜰폰, 가장 싼 곳은?", best_line()))
        qa.append(("eSIM 요금제는 몇 개인가요?",
                   f"eSIM이 표기된 알뜰폰 요금제는 {n:,}개({ncar}개사)이고, 이 중 {nfree:,}개는 요금제명에 ‘eSIM 무료’를 표기하고 있습니다."))
        qa.append(("eSIM 유심비도 무료인가요?",
                   f"요금제명에 eSIM 무료를 표기한 요금제는 {nfree:,}개이고, 나머지 {n - nfree}개는 eSIM 지원만 표기되어 있을 수 있습니다. 유심비·개통비는 가입 전 통신사 공식 채널에서 확인하세요."))
        qa.append(("eSIM은 어떻게 개통하나요?",
                   "QR 코드를 받아 휴대폰 설정에서 내려받으면 됩니다. 통신사 앱에서 eSIM을 선택해 개통하는 경우가 많고, 기기·통신사에 따라 지원 여부가 다릅니다."))
        return qa

    if slug == 'payback':
        nzero = sum(1 for r in rows if r[15] == 0)
        note = best[14] or ''
        per = f"페이백 체감 {won(best[15])}원" if best[15] >= 0 else "페이백"
        qa.append(("페이백 알뜰폰, 체감가 가장 싼 곳은?",
                   f"{bc} {best[3]}입니다. 현재 월 {won(best[10])}원 · {per}" + (f"({note})" if note else '') + f" ({LASTMOD} 기준)."))
        qa.append(("페이백 체감가가 0원인 요금제도 있나요?",
                   f"네, 이 페이지 {n}개 중 체감가가 0원인 요금제는 {nzero}개입니다."))
        qa.append(("페이백 체감가는 실제 청구 금액인가요?",
                   "아니요. 체감가는 네이버페이·상품권 등 페이백을 월 요금에서 뺀 참고 금액으로 실제 청구 금액과 다릅니다. 지급 조건과 시점은 통신사마다 다르고, 12개월 총액에도 페이백은 반영하지 않았습니다."))
        qa.append(("페이백 요금제는 몇 개인가요?",
                   f"페이백 혜택이 있는 알뜰폰 요금제는 {n:,}개({ncar}개사)입니다. 이 중 평생할인 요금제는 {len(life):,}개입니다."))
        return qa

    if slug in ('millie', 'genie'):
        svc = '밀리의서재' if slug == 'millie' else '지니뮤직'
        qa.append((f"{svc} 무료 알뜰폰, 가장 싼 곳은?", best_line()))
        if life:
            qa.append((f"{svc} 평생 포함된 요금제도 있나요?",
                       f"네, 평생할인 요금제가 {len(life):,}개 있습니다. 가장 싼 평생할인 요금제는 {CARRIERS[life[0][0]]} {life[0][3]} 월 {won(life[0][10])}원입니다."))
        else:
            qa.append((f"{svc} 평생 포함된 요금제도 있나요?",
                       f"평생할인으로 {svc}이 포함된 요금제는 없습니다. 기간할인 요금제 {len(disc_rows):,}개 중에서 고르면 됩니다."))
        qa.append((f"{svc} 포함 여부는 어떻게 알 수 있나요?",
                   f"알뜰픽은 요금제명·혜택 문구에 {svc}이 적힌 요금제를 모았습니다. 무료 제공 기간과 방식은 통신사마다 다르므로 가입 전 공식 채널에서 확인하세요."))
        qa.append((f"{svc} 요금제는 몇 개인가요?",
                   f"{svc}이 포함된 알뜰폰 요금제는 {n:,}개({ncar}개사)입니다."))
        return qa

    if slug == 'ott':
        bc2 = brand_counts(rows, 8)
        qa.append(("OTT 무료 알뜰폰, 가장 싼 곳은?", best_line()))
        qa.append(("어떤 OTT가 들어 있나요?",
                   f"이 페이지 {n}개 기준으로 " + ', '.join(f"{k} {v}개" for k, v in bc2.most_common(5)) + " 순입니다. 요금제마다 포함된 OTT와 제공 기간이 다릅니다."))
        if life:
            qa.append(("OTT 평생 제공 요금제도 있나요?",
                       f"네, 평생할인 요금제가 {len(life):,}개 있습니다. 가장 싼 평생할인 요금제는 {CARRIERS[life[0][0]]} {life[0][3]} 월 {won(life[0][10])}원입니다."))
        qa.append(("OTT 제휴 요금제는 몇 개인가요?",
                   f"OTT·유튜브 제휴가 있는 알뜰폰 요금제는 {n:,}개({ncar}개사)입니다."))
        return qa

    if slug == 'convenience':
        bc2 = brand_counts(rows, 16)
        qa.append(("편의점·카페 혜택 알뜰폰, 가장 싼 곳은?", best_line()))
        qa.append(("어떤 편의점·카페 브랜드가 있나요?",
                   f"이 페이지 {n:,}개 기준으로 " + ', '.join(f"{k} {v:,}개" for k, v in bc2.most_common(10)) + " 순입니다. 혜택 지급 방식과 기간은 통신사마다 다릅니다."))
        if life:
            qa.append(("편의점·카페 혜택 평생 요금제도 있나요?",
                       f"네, 평생할인 요금제가 {len(life):,}개 있습니다. 가장 싼 평생할인 요금제는 {CARRIERS[life[0][0]]} {life[0][3]} 월 {won(life[0][10])}원입니다."))
        qa.append(("편의점·카페 제휴 요금제는 몇 개인가요?",
                   f"편의점·카페 제휴 혜택이 있는 알뜰폰 요금제는 {n:,}개({ncar}개사)입니다."))
        return qa

    if slug in ('1mbps', '3mbps', '5mbps'):
        sp = {'1mbps': '1Mbps', '3mbps': '3Mbps', '5mbps': '5Mbps'}[slug]
        qc = Counter(QOS[r[6]] if r[6] >= 0 else 'none' for r in ROWS)
        what = {
            '1mbps': "메신저·지도·음악 감상에는 충분하지만 영상은 144p~240p 수준으로 끊길 수 있습니다.",
            '3mbps': "메신저·지도·음악과 360p~480p 저화질 영상까지는 무난합니다.",
            '5mbps': "480p~720p 영상 시청과 웹서핑이 쾌적합니다. 데이터 소진 후 10Mbps를 원하면 10Mbps 무제한 페이지도 확인해 보세요.",
        }[slug]
        qa.append((f"{sp} 무제한, 가장 싼 곳은?", best_line()))
        qa.append((f"{sp}면 뭐 할 수 있나요?",
                   what + f" 알뜰픽 기준 1Mbps {qc['1Mbps']:,}개, 3Mbps {qc['3Mbps']:,}개, 5Mbps {qc['5Mbps']:,}개, 10Mbps {qc['10Mbps']:,}개입니다."))
        qa.append(("할인 끝나고 오르는 금액은?",
                   f"이 페이지 {n:,}개 중 기간할인 요금제는 {len(disc_rows):,}개입니다. 가장 싼 {bc} {best[3]}은 {after_txt(best)}입니다."))
        if life:
            qa.append((f"{sp} 평생요금제도 있나요?",
                       f"네, 평생할인 요금제가 {len(life):,}개 있습니다. 가장 싼 평생요금제는 {CARRIERS[life[0][0]]} {life[0][3]} 월 {won(life[0][10])}원입니다."))
        return qa

    if slug == '10mbps':
        n180 = sum(1 for r in rows if r[5] == 180)
        n200 = sum(1 for r in rows if r[5] == 200)
        nover = sum(1 for r in rows if r[5] > 200)
        qa.append(("10Mbps 무제한, 가장 싼 곳은?", best_line()))
        qa.append(("10Mbps면 영상·웹서핑 괜찮나요?",
                   "네. 10Mbps는 5Mbps의 2배, 1Mbps의 10배 속도로 데이터 소진 후에도 HD 영상 시청과 웹서핑이 무리 없습니다. 5Mbps는 저화질 영상까지, 1Mbps는 메신저·지도·음악에 적합합니다."))
        qa.append(("10Mbps 요금제 데이터는 몇 GB인가요?",
                   f"10Mbps 요금제 {n}개 중 월 180GB가 {n180}개, 200GB가 {n200}개, 200GB 초과가 {nover}개입니다. 모두 데이터 소진 후 10Mbps로 계속 쓸 수 있습니다."))
        if life:
            qa.append(("10Mbps 평생요금제도 있나요?",
                       f"네, 평생할인 요금제가 {len(life)}개 있습니다. 가장 싼 곳은 {CARRIERS[life[0][0]]} {life[0][3]} 월 {won(life[0][10])}원입니다."))
        return qa

    if slug == '180gb':
        l10 = [r for r in life if r[6] >= 0 and QOS[r[6]] == '10Mbps']
        qa.append(("180GB 알뜰폰, 가장 싼 곳은?",
                   f"{bc} {best[3]} 월 {won(best[10])}원입니다. {best[4]} · 통화 {best[7]} · 180GB 요금제 {n}개 중 가장 쌉니다 ({LASTMOD} 기준)."))
        qa.append(("할인 끝나고 오르는 금액은?",
                   f"기간할인 요금제 {len(disc_rows)}개는 할인 종료 후 정가로 오릅니다. 가장 싼 {bc} {best[3]}은 {after_txt(best)}이고, 12개월 총액은 {won(total_for(best, 12))}원입니다."))
        if l10:
            qa.append(("180GB+10Mbps 평생요금제도 있나요?",
                       f"네, 180GB+10Mbps 평생할인 요금제가 {len(l10)}개 있습니다. 가장 싼 곳은 {CARRIERS[l10[0][0]]} {l10[0][3]} 월 {won(l10[0][10])}원입니다."))
        else:
            qa.append(("180GB+10Mbps 평생요금제도 있나요?",
                       f"180GB+10Mbps 평생할인 요금제는 없습니다. 180GB 요금제 중 평생할인은 {len(life)}개이고, 가장 싼 곳은 {CARRIERS[life[0][0]]} {life[0][3]} 월 {won(life[0][10])}원입니다."))
        qa.append(("월 180GB면 유튜브 몇 시간 정도 보나요?",
                   "유튜브 기준 1080p는 시간당 약 1.5GB, 720p는 시간당 약 0.9GB를 씁니다. 월 180GB면 1080p로 약 120시간, 720p로 약 200시간 볼 수 있습니다. 화질·광고·테더링에 따라 달라질 수 있습니다."))
        return qa

    if slug in ('5g', 'lte'):
        n5 = sum(1 for r in ROWS if r[2] == 1)
        nl = sum(1 for r in ROWS if r[2] == 0)
        svc = '5G' if slug == '5g' else 'LTE'
        qa.append((f"{svc} 알뜰폰, 가장 싼 곳은?", best_line()))
        qa.append((f"{svc} 요금제는 몇 개인가요?",
                   f"{svc} 알뜰폰 요금제는 {n:,}개({ncar}개사)입니다. 알뜰픽 전체 {N_ALL:,}개 중 5G는 {n5:,}개, LTE는 {nl:,}개입니다."))
        if life:
            qa.append((f"{svc} 평생요금제도 있나요?",
                       f"네, 평생할인 요금제가 {len(life):,}개 있습니다. 가장 싼 평생할인 요금제는 {CARRIERS[life[0][0]]} {life[0][3]} 월 {won(life[0][10])}원입니다."))
        qa.append(("LTE와 5G 중 뭘 골라야 하나요?",
                   "LTE는 월 0원부터 시작하는 저가 상품이 많고, 5G는 데이터가 많은 상품이 주로 있습니다. 쓰는 양과 예산에 맞춰 고르면 됩니다."))
        return qa

    if slug == 'unlimited-call':
        npaid = sum(1 for r in ROWS if not r[9])
        qa.append(("통화 무제한 알뜰폰, 가장 싼 곳은?", best_line()))
        qa.append(("통화 무제한 요금제는 몇 개인가요?",
                   f"통화가 무제한인 알뜰폰 요금제는 {n:,}개({ncar}개사)입니다. 알뜰픽 전체 {N_ALL:,}개 중 통화가 분 단위로 유료인 요금제는 {npaid:,}개입니다."))
        if life:
            qa.append(("통화 무제한 평생요금제도 있나요?",
                       f"네, 평생할인 요금제가 {len(life):,}개 있습니다. 가장 싼 평생요금제는 {CARRIERS[life[0][0]]} {life[0][3]} 월 {won(life[0][10])}원입니다."))
        return qa

    # fallback (망·용량·평생 등 기존 랜딩)
    qa.append((f"{cfg['label']} 가장 싼 곳은?", best_line()))
    qa.append((f"{cfg['label']}는 몇 개인가요?",
               f"{n:,}개({ncar}개사)입니다. 요금제가 많은 통신사는 {top3_txt(rows)} 순이며, 알뜰픽 전체 {N_ALL:,}개 중 해당 조건을 충족하는 요금제입니다."))
    if disc_rows:
        qa.append(("할인 끝나고 오르는 금액은?",
                   f"기간할인 요금제 {len(disc_rows):,}개는 할인 기간이 끝나면 정가로 오릅니다. 이 목록에서 가장 싼 {bc} {best[3]}은 {after_txt(best)}입니다."))
    if life:
        qa.append(("평생요금제도 있나요?",
                   f"네, 평생할인 요금제가 {len(life):,}개 있습니다. 가장 싼 평생할인 요금제는 {CARRIERS[life[0][0]]} {life[0][3]} 월 {won(life[0][10])}원입니다."))
    qa.append(("가격·혜택은 바뀌나요?",
               f"통신사 프로모션에 따라 달라질 수 있습니다. 이 페이지 수치는 {LASTMOD} 기준이며, 가입 전 각 통신사 공식 채널에서 최종 조건을 확인하세요."))
    return qa




# ---------------- page registry (기존 27개 랜딩) ----------------
def _mk(slug, nav, dot, crumb, kicker, h1, label, keywords, desc, lead, filt, **kw):
    d = dict(slug=slug, nav=nav, dot=dot, crumb=crumb, kicker=kicker, h1=h1, label=label,
             keywords=keywords, desc=desc, lead=lead, filt=filt)
    d.update(kw)
    return d

OLD_PAGES = [
    _mk('skt', 'SKT망 알뜰폰', 'skt', 'SKT망 알뜰폰', 'SKT망 · 알뜰폰 최저가', 'SKT망 알뜰폰 요금제 최저가 비교', 'SKT망 알뜰폰 요금제',
        'SKT망 알뜰폰, SKT 알뜰폰 요금제, SKT망 알뜰폰 최저가, SKT 알뜰요금제, 알뜰폰 최저가, 알뜰요금제, 알뜰픽',
        'SKT망 알뜰폰 요금제 {n:,}개를 현재 월 요금이 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 데이터·통화·평생할인·12개월 총액까지 한눈에 비교하세요.',
        'SKT망 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.', lambda r: r[1] == 0),
    _mk('kt', 'KT망 알뜰폰', 'kt', 'KT망 알뜰폰', 'KT망 · 알뜰폰 최저가', 'KT망 알뜰폰 요금제 최저가 비교', 'KT망 알뜰폰 요금제',
        'KT망 알뜰폰, KT 알뜰폰 요금제, KT망 알뜰폰 최저가, KT 알뜰요금제, 알뜰폰 최저가, 알뜰요금제, 알뜰픽',
        'KT망 알뜰폰 요금제 {n:,}개를 현재 월 요금이 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 데이터·통화·평생할인·12개월 총액까지 한눈에 비교하세요.',
        'KT망 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.', lambda r: r[1] == 1),
    _mk('lgu', 'LG U+망 알뜰폰', 'lgu', 'LG U+망 알뜰폰', 'LG U+망 · 알뜰폰 최저가', 'LG U+망 알뜰폰 요금제 최저가 비교', 'LG U+망 알뜰폰 요금제',
        'LG U+망 알뜰폰, LG유플러스 알뜰폰 요금제, LG U+ 알뜰폰 최저가, U+ 알뜰요금제, 알뜰폰 최저가, 알뜰요금제, 알뜰픽',
        'LG U+망 알뜰폰 요금제 {n:,}개를 현재 월 요금이 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 데이터·통화·평생할인·12개월 총액까지 한눈에 비교하세요.',
        'LG U+망 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.', lambda r: r[1] == 2),
    _mk('lifetime', '평생요금제', 'all', '평생요금제', '평생요금제 · 평생할인 최저가', '알뜰폰 평생요금제 최저가 비교', '알뜰폰 평생요금제',
        '알뜰폰 평생요금제, 평생요금제 최저가, 알뜰폰 평생할인, 평생요금제 비교, 알뜰요금제, 알뜰폰 최저가, 알뜰픽',
        '요금이 평생 유지되는 알뜰폰 평생요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 데이터·통화·12개월 총액까지 비교하세요.',
        '알뜰폰 평생요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.', is_life),
    _mk('unlimited', '데이터 무제한(QoS)', 'all', '데이터 무제한(QoS)', '무제한 · QoS 최저가', '알뜰폰 데이터 무제한(QoS) 최저가 비교', '알뜰폰 데이터 무제한(QoS) 요금제',
        '알뜰폰 데이터 무제한, 알뜰폰 무제한 요금제, 알뜰폰 QoS, 1Mbps 무제한, 알뜰요금제, 알뜰폰 최저가, 알뜰픽',
        '알뜰폰 데이터 무제한(QoS) 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 완전 무제한부터 1Mbps·3Mbps·5Mbps QoS까지 최저 월 {min:,}원부터 비교하세요.',
        '알뜰폰 데이터 무제한(QoS) 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.', lambda r: r[6] >= 0 or r[5] >= 9999),
    _mk('5gb', '5GB 이상', 'all', '5GB 이상', '5GB 이상 · 최저가', '알뜰폰 5GB 이상 요금제 최저가 비교', '알뜰폰 5GB 이상 요금제',
        '알뜰폰 5GB, 알뜰폰 5GB 요금제, 5GB 이상 최저가, 알뜰요금제, 알뜰폰 최저가, 알뜰픽',
        '알뜰폰 5GB 이상 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 데이터·통화·평생할인·12개월 총액까지 비교하세요.',
        '알뜰폰 5GB 이상 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.', lambda r: r[5] >= 5),
    _mk('10gb', '10GB 이상', 'all', '10GB 이상', '10GB 이상 · 최저가', '알뜰폰 10GB 이상 요금제 최저가 비교', '알뜰폰 10GB 이상 요금제',
        '알뜰폰 10GB, 알뜰폰 10GB 요금제, 10GB 이상 최저가, 알뜰요금제, 알뜰폰 최저가, 알뜰픽',
        '알뜰폰 10GB 이상 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 데이터·통화·평생할인·12개월 총액까지 비교하세요.',
        '알뜰폰 10GB 이상 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.', lambda r: r[5] >= 10),
    _mk('15gb', '15GB 이상', 'all', '15GB 이상', '15GB 이상 · 최저가', '알뜰폰 15GB 이상 요금제 최저가 비교', '알뜰폰 15GB 이상 요금제',
        '알뜰폰 15GB, 알뜰폰 15GB 요금제, 15GB 이상 최저가, 알뜰요금제, 알뜰폰 최저가, 알뜰픽',
        '알뜰폰 15GB 이상 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 데이터·통화·평생할인·12개월 총액까지 비교하세요.',
        '알뜰폰 15GB 이상 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.', lambda r: r[5] >= 15),
    _mk('71gb', '71GB(11GB+일2GB)', 'all', '71GB(11GB+일2GB)', '71GB 이상 · 고용량 최저가', '알뜰폰 71GB(11GB+일2GB) 최저가 비교', '알뜰폰 71GB(11GB+일2GB) 이상 요금제',
        '알뜰폰 71GB, 11GB 일2GB, 알뜰폰 대용량 요금제, 71GB 이상 최저가, 알뜰요금제, 알뜰픽',
        '알뜰폰 71GB(11GB+일2GB) 이상 고용량 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 데이터·QoS·통화까지 비교하세요.',
        '알뜰폰 71GB 이상 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.', lambda r: r[5] >= 71),
    _mk('100gb', '100GB 이상', 'all', '100GB 이상', '100GB 이상 · 대용량 최저가', '알뜰폰 100GB 이상 대용량 최저가 비교', '알뜰폰 100GB 이상 요금제',
        '알뜰폰 100GB, 알뜰폰 대용량 요금제, 100GB 이상 최저가, 알뜰요금제, 알뜰폰 최저가, 알뜰픽',
        '알뜰폰 100GB 이상 대용량 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 데이터·QoS·평생할인까지 비교하세요.',
        '알뜰폰 100GB 이상 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.', lambda r: r[5] >= 100),
    _mk('carriers', f'통신사 {N_CAR}곳 최저가', 'all', f'통신사 {N_CAR}곳 최저가', '알뜰폰 통신사 · 최저가', f'알뜰폰 통신사 {N_CAR}곳 최저가 비교', '알뜰폰 통신사별 최저가 요금제',
        '알뜰폰 통신사, 알뜰폰 통신사 추천, 알뜰폰 통신사별 요금제, 알뜰폰 최저가, 알뜰요금제, 알뜰픽',
        f'알뜰폰 통신사 {N_CAR}곳의 최저가 요금제와 전체 요금제 {{n:,}}개 중 최저가 TOP 50을 한 번에. 통신사별 최저 월 {{min:,}}원부터 비교하세요.',
        f'알뜰폰 통신사 {N_CAR}곳 각각의 최저가 요금제와 전체 요금제 {{n:,}}개 중 최저가 TOP 50을 한눈에 비교하세요.', lambda r: True, carriers=True),
]

def _opt_has(r, bit): return opt_has(r, bit)

NEW_FILTERS = {
    'free': lambda r: r[10] == 0,
    'usim-free': lambda r: bool(r[23] & 8) or r[19] == 0,
    'esim': lambda r: 'esim' in r[3].lower(),
    'payback': lambda r: bool(r[13]),
    'millie': lambda r: _opt_has(r, 2),
    'genie': lambda r: _opt_has(r, 1),
    'ott': lambda r: _opt_has(r, 8),
    'convenience': lambda r: _opt_has(r, 16),
    '1mbps': lambda r: r[6] >= 0 and QOS[r[6]] == '1Mbps',
    '3mbps': lambda r: r[6] >= 0 and QOS[r[6]] == '3Mbps',
    '5mbps': lambda r: r[6] >= 0 and QOS[r[6]] == '5Mbps',
    '10mbps': lambda r: r[6] >= 0 and QOS[r[6]] == '10Mbps',
    '180gb': lambda r: r[5] == 180.0 or '180G' in r[3] or '180GB' in r[4],
    '5g': lambda r: r[2] == 1,
    'lte': lambda r: r[2] == 0,
    'unlimited-call': lambda r: r[9] == 1,
}

NEW_PAGES = [
    dict(slug='free', nav='0원 요금제', dot='all', crumb='0원 요금제', kicker='0원 · 알뜰폰 최저가',
         h1='0원 알뜰폰 요금제 최저가 비교', label='0원 알뜰폰 요금제',
         keywords='0원 요금제, 0원 알뜰폰, 알뜰폰 0원 요금제, 무료 알뜰폰 요금제, 알뜰폰 최저가, 알뜰요금제, 알뜰픽',
         desc='현재 월 0원인 알뜰폰 요금제 {n:,}개를 전부 정리. 0원 요금제의 할인 기간과 할인 종료 후 정가, 12개월 총액까지 한눈에 비교하세요.',
         lead='현재 월 요금이 0원인 알뜰폰 요금제 {n:,}개를 모두 정리했습니다. 0원 요금제의 할인 기간 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.'),
    dict(slug='usim-free', nav='유심 무료', dot='all', crumb='유심 무료', kicker='유심 무료 · 알뜰폰 최저가',
         h1='유심 무료 알뜰폰 요금제 최저가 비교', label='유심 무료 알뜰폰 요금제',
         keywords='유심 무료, 유심무료 알뜰폰, 유심비 무료, 유심 공짜, eSIM 무료, 알뜰폰 유심, 알뜰폰 최저가, 알뜰픽',
         desc='유심·eSIM 무료 혜택이 있는 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 유심비 0원 요금제를 현재 월 요금·데이터·통화·12개월 총액으로 비교하세요.',
         lead='유심·eSIM 무료 혜택이 있는 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.'),
    dict(slug='esim', nav='eSIM 알뜰폰', dot='all', crumb='eSIM', kicker='eSIM · 알뜰폰 최저가',
         h1='eSIM 알뜰폰 요금제 최저가 비교', label='eSIM 알뜰폰 요금제',
         keywords='eSIM 알뜰폰, eSIM 요금제, eSIM 무료, 알뜰폰 eSIM, eSIM 개통, 알뜰폰 최저가, 알뜰픽',
         desc='eSIM 무료 등 eSIM이 표기된 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. eSIM 요금제의 현재 월 요금·데이터·12개월 총액을 비교하세요.',
         lead='eSIM 무료 등 eSIM 지원이 표기된 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.'),
    dict(slug='payback', nav='페이백·체감가', dot='all', crumb='페이백', kicker='페이백 · 체감가 최저가',
         h1='알뜰폰 페이백·체감가 최저가 비교', label='페이백 알뜰폰 요금제',
         keywords='알뜰폰 페이백, 페이백 요금제, 알뜰폰 체감가, 네이버페이 페이백, 알뜰폰 최저가, 알뜰요금제, 알뜰픽',
         desc='네이버페이·상품권 등 페이백 혜택이 있는 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 페이백 체감가와 현재 월 요금·12개월 총액을 함께 비교하세요.',
         lead='페이백 혜택이 있는 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 페이백 체감가 · 할인 후 정가 · 12개월 총액을 한눈에 비교하세요.',
         mode='payback'),
    dict(slug='millie', nav='밀리의서재', dot='all', crumb='밀리의서재', kicker='밀리의서재 · 구독 결합 최저가',
         h1='밀리의서재 알뜰폰 요금제 최저가 비교', label='밀리의서재 알뜰폰 요금제',
         keywords='밀리의서재 알뜰폰, 밀리의서재 요금제, 밀리 알뜰폰, 밀리의서재 무료, 전자책 알뜰폰, 알뜰폰 최저가, 알뜰픽',
         desc='밀리의서재 구독이 포함된 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 밀리의서재 혜택과 현재 월 요금·데이터·12개월 총액을 비교하세요.',
         lead='밀리의서재 구독이 포함된 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.',
         opt_mask=2),
    dict(slug='genie', nav='지니뮤직', dot='all', crumb='지니뮤직', kicker='지니뮤직 · 음악 구독 결합 최저가',
         h1='지니뮤직 알뜰폰 요금제 최저가 비교', label='지니뮤직 알뜰폰 요금제',
         keywords='지니뮤직 알뜰폰, 지니뮤직 요금제, 지니 알뜰폰, 지니뮤직 무료, 음악 구독 알뜰폰, 알뜰폰 최저가, 알뜰픽',
         desc='지니뮤직 구독이 포함된 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 지니뮤직 혜택과 현재 월 요금·데이터·통화·12개월 총액을 비교하세요.',
         lead='지니뮤직 구독이 포함된 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.',
         opt_mask=1),
    dict(slug='ott', nav='OTT 제휴', dot='all', crumb='OTT', kicker='OTT·유튜브 · 구독 결합 최저가',
         h1='OTT 제휴 알뜰폰 요금제 최저가 비교', label='OTT 제휴 알뜰폰 요금제',
         keywords='OTT 알뜰폰, 넷플릭스 알뜰폰, 웨이브 알뜰폰, 왓챠 알뜰폰, 티빙 알뜰폰, OTT 제휴 요금제, 알뜰픽',
         desc='웨이브·왓챠·넷플릭스 등 OTT 제휴가 있는 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. OTT 무료 구독과 현재 월 요금·12개월 총액을 비교하세요.',
         lead='OTT·유튜브 제휴가 있는 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.',
         opt_mask=8),
    dict(slug='convenience', nav='편의점·카페', dot='all', crumb='편의점·카페', kicker='편의점·카페 · 제휴 혜택 최저가',
         h1='편의점·카페 혜택 알뜰폰 요금제 최저가 비교', label='편의점·카페 혜택 알뜰폰 요금제',
         keywords='편의점 알뜰폰, 카페 알뜰폰, 메가커피 알뜰폰, 이마트24 알뜰폰, 스타벅스 알뜰폰, GS25 알뜰폰, 제휴 혜택 알뜰폰, 알뜰픽',
         desc='이마트24·메가커피·CU·스타벅스 등 편의점·카페 제휴 혜택이 있는 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 현재 월 요금과 12개월 총액까지 비교하세요.',
         lead='편의점·카페 제휴 혜택이 있는 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.',
         opt_mask=16),
    dict(slug='1mbps', nav='1Mbps 무제한', dot='all', crumb='1Mbps 무제한', kicker='QoS 1Mbps · 무제한 최저가',
         h1='1Mbps 무제한 알뜰폰 요금제 최저가 비교', label='1Mbps 무제한 알뜰폰 요금제',
         keywords='1Mbps 무제한, 1Mbps 요금제, 알뜰폰 1Mbps, QoS 1Mbps, 알뜰폰 무제한, 알뜰폰 최저가, 알뜰픽',
         desc='데이터 소진 후 1Mbps 속도로 계속 쓸 수 있는 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 현재 월 요금과 12개월 총액을 비교하세요.',
         lead='데이터를 다 쓴 뒤에도 1Mbps 속도로 계속 쓸 수 있는 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.'),
    dict(slug='3mbps', nav='3Mbps 무제한', dot='all', crumb='3Mbps 무제한', kicker='QoS 3Mbps · 무제한 최저가',
         h1='3Mbps 무제한 알뜰폰 요금제 최저가 비교', label='3Mbps 무제한 알뜰폰 요금제',
         keywords='3Mbps 무제한, 3Mbps 요금제, 알뜰폰 3Mbps, QoS 3Mbps, 알뜰폰 무제한, 알뜰폰 최저가, 알뜰픽',
         desc='데이터 소진 후 3Mbps 속도로 계속 쓸 수 있는 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 현재 월 요금과 12개월 총액을 비교하세요.',
         lead='데이터를 다 쓴 뒤에도 3Mbps 속도로 계속 쓸 수 있는 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.'),
    dict(slug='5mbps', nav='5Mbps 무제한', dot='all', crumb='5Mbps 무제한', kicker='QoS 5Mbps · 무제한 최저가',
         h1='5Mbps 무제한 알뜰폰 요금제 최저가 비교', label='5Mbps 무제한 알뜰폰 요금제',
         keywords='5Mbps 무제한, 5Mbps 요금제, 알뜰폰 5Mbps, QoS 5Mbps, 알뜰폰 무제한, 알뜰폰 최저가, 알뜰픽',
         desc='데이터 소진 후 5Mbps 속도로 계속 쓸 수 있는 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 현재 월 요금과 12개월 총액을 비교하세요.',
         lead='데이터를 다 쓴 뒤에도 5Mbps 속도로 계속 쓸 수 있는 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.'),
    dict(slug='10mbps', nav='10Mbps 무제한', dot='all', crumb='10Mbps 무제한', kicker='QoS 10Mbps · 무제한 최저가',
         h1='10Mbps 무제한 알뜰폰 요금제 최저가 비교', label='10Mbps 무제한 알뜰폰 요금제',
         keywords='10Mbps 무제한, 10Mbps 요금제, 알뜰폰 10Mbps, QoS 10Mbps, 180GB 10Mbps, 알뜰폰 무제한, 알뜰폰 최저가, 알뜰픽',
         desc='데이터 소진 후 10Mbps 속도로 계속 쓸 수 있는 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 현재 월 요금과 12개월 총액을 비교하세요.',
         lead='데이터를 다 쓴 뒤에도 10Mbps 속도로 계속 쓸 수 있는 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.'),
    dict(slug='180gb', nav='180GB 이상', dot='all', crumb='180GB 이상', kicker='180GB·10Mbps · 고용량 가성비',
         h1='알뜰폰 180GB 이상 최저가 비교', label='180GB 이상 알뜰폰 요금제',
         keywords='180GB 알뜰폰, 180GB 요금제, 알뜰폰 180GB, 180GB 무제한, 180GB 10Mbps, 고용량 알뜰폰, 알뜰폰 최저가, 알뜰픽',
         desc='월 180GB 이상 또는 180G 표기 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 180GB·10Mbps 조합과 12개월 총액까지 비교하세요.',
         lead='월 180GB 이상 또는 180G로 표기된 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 180GB·10Mbps 조합, 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 통화를 한눈에 비교하세요.'),
    dict(slug='5g', nav='5G 알뜰폰', dot='all', crumb='5G', kicker='5G · 알뜰폰 최저가',
         h1='5G 알뜰폰 요금제 최저가 비교', label='5G 알뜰폰 요금제',
         keywords='5G 알뜰폰, 5G 알뜰폰 요금제, 5G 요금제, 알뜰폰 5G, 5G 무제한, 알뜰폰 최저가, 알뜰픽',
         desc='5G 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 데이터·QoS·통화·12개월 총액까지 비교하세요.',
         lead='5G 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.'),
    dict(slug='lte', nav='LTE 알뜰폰', dot='all', crumb='LTE', kicker='LTE · 알뜰폰 최저가',
         h1='LTE 알뜰폰 요금제 최저가 비교', label='LTE 알뜰폰 요금제',
         keywords='LTE 알뜰폰, LTE 알뜰폰 요금제, LTE 요금제, 알뜰폰 LTE, LTE 무제한, 알뜰폰 최저가, 알뜰픽',
         desc='LTE 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 데이터·QoS·통화·12개월 총액까지 비교하세요.',
         lead='LTE 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.'),
    dict(slug='unlimited-call', nav='통화 무제한', dot='all', crumb='통화 무제한', kicker='통화 무제한 · 알뜰폰 최저가',
         h1='통화 무제한 알뜰폰 요금제 최저가 비교', label='통화 무제한 알뜰폰 요금제',
         keywords='통화 무제한, 통화무제한 알뜰폰, 알뜰폰 통화 무제한, 무제한 통화 요금제, 알뜰폰 최저가, 알뜰요금제, 알뜰픽',
         desc='통화 무제한이 포함된 알뜰폰 요금제 {n:,}개를 싼 순서로 TOP 50 정리. 최저 월 {min:,}원부터 데이터·QoS·12개월 총액까지 비교하세요.',
         lead='음성 통화가 무제한인 알뜰폰 요금제를 현재 월 요금이 싼 순서로 정리했습니다. 현재 월 요금 · 할인 후 정가 · 12개월 총액 · 데이터 · 통화를 한눈에 비교하세요.'),
]
for p in NEW_PAGES:
    p['filt'] = NEW_FILTERS[p['slug']]

ALL_PAGES = OLD_PAGES + NEW_PAGES
PAGE_BY_SLUG = {p['slug']: p for p in ALL_PAGES}

SUBS = {}

def build_grids():
    for p in ALL_PAGES:
        rows = stats_for(p)
        SUBS[p['slug']] = (rows, sub_for(p, rows))

# ---------------- 인터넷 결합 (공식 확인, 2026-12-24 유지) ----------------
ISP_KEYS = ['skb', 'kt', 'uplus']
ISP_NET = {'skb': 0, 'kt': 1, 'uplus': 2}
ISP_BRANDS = {
    'skb': {'SK세븐모바일','KB리브모바일','이야기모바일','아이즈모바일','토스모바일','모빙','유니컴즈','티플러스','스마텔','조이텔'},
    'kt': {'프리티','이지모바일','KT엠모바일','WELL','위너스텔','모빙','유니컴즈','이야기모바일','KB리브모바일','쉐이크모바일','토스모바일','고고모바일','핀다이렉트','티플러스','아이즈모바일','KT스카이라이프','스마텔','에이모바일','A모바일','아시아모바일'},
    'uplus': {'KB리브모바일','스마텔','아이즈모바일','에이모바일','A모바일','에스원안심모바일','모빙','유니컴즈','이지모바일','KCTV','인스모바일','큰사람','이야기모바일','에르엘','아시아모바일','티플러스','KG모바일','마블링','핀다이렉트','찬스모바일','시월모바일','U+유모바일','LG헬로모바일','토스모바일','모나','슈가모바일','프리티'},
}
INET_EXCL_RE = re.compile(r'선불|데이터\s*쉐어링|데이터쉐어링|쉐어링|태블릿|M2M|IoT|법인')
RE_SKB_TXT = re.compile(r'SK브로드밴드|SKB')
RE_UP_TXT = re.compile(r'(?:유플러스|U\+|LGU\+|LG\s*U\+)[^가-힣]{0,8}(?:인터넷|IPTV)|인터넷\s*/\s*IPTV\s*결합|U\+?인터넷결합')
RE_KT_TXT = re.compile(r'KT\s*인터넷|KT\s*IPTV|스카이라이프\s*인터넷')
GIFT_RE = re.compile(r'상품권|혜택|사은품|증정')
DED_TXT_RE = re.compile(r'결합\s*요금제|결합시\s*상품권\s*증정\s*요금제')
DED_NAME_RE = re.compile(r'인터넷\s*결합|인터넷결합|홈결합')
DATA_RE = re.compile(r'(?:결합|SOLO|솔로결합|우리결합|랜덤결합|추천결합)[^·]{0,24}(?:GB|데이터)|(?:GB|데이터)[^·]{0,10}결합|SOLO\s*결합|솔로결합|우리결합|랜덤결합|추천결합|혼자\s*결합|헬로모바일\s*결합', re.I)

def _spec_ok(r):
    dt = str(r[4] or '')
    if re.search(r'매일\s*5\s*GB|일\s*5\s*GB', dt):
        return True
    if r[2] == 1:
        return r[5] >= 9
    return r[5] >= 11

def classify_plans():
    info = {k: {'strict': [], 'partner': []} for k in ISP_KEYS}
    for i, r in enumerate(ROWS):
        nm = str(r[3] or '')
        if INET_EXCL_RE.search(nm):
            continue
        texts = [EVT_T[e[1]] for e in (r[22] or [])]
        skb_txts = [t for t in texts if RE_SKB_TXT.search(t) and re.search(r'인터넷|IPTV|케이블|결합', t)]
        up_txts = [t for t in texts if RE_UP_TXT.search(t)]
        kt_pl = any(RE_KT_TXT.search(t) for t in texts) or (r[1] == 1 and bool(DED_NAME_RE.search(nm)))
        skb_pl = bool(skb_txts) or (r[1] == 0 and bool(DED_NAME_RE.search(nm)))
        up_pl = bool(up_txts) or (r[1] == 2 and bool(DED_NAME_RE.search(nm)))
        data = False; data_text = ''
        for t in texts:
            if DATA_RE.search(t) and '상품권' not in t:
                data = True
                if not data_text: data_text = t
        if not data and '결합' in nm and re.search(r'GB', nm, re.I) and '인터넷' not in nm:
            data = True; data_text = nm
        for key in ISP_KEYS:
            op_ok = (r[1] == ISP_NET[key] and CARRIERS[r[0]] in ISP_BRANDS[key])
            pl = {'skb': skb_pl, 'kt': kt_pl, 'uplus': up_pl}[key]
            ok = op_ok or pl
            if not ok:
                continue
            sok = _spec_ok(r) if (key == 'uplus' and pl) else True
            conf = bool(pl and sok)
            tx = up_txts if key == 'uplus' else (skb_txts if key == 'skb' else [])
            gift = bool(pl and any(GIFT_RE.search(t) for t in tx))
            ded = bool(pl and (DED_NAME_RE.search(nm) or any(DED_TXT_RE.search(t) for t in tx)))
            rec = dict(i=i, r=r, conf=conf, ok=ok, data=data, data_text=data_text, gift=gift, ded=ded, texts=tx)
            info[key]['partner'].append(rec)
            if conf:
                info[key]['strict'].append(rec)
    for k in ISP_KEYS:
        info[k]['strict'].sort(key=lambda x: sortkey(x['r']))
        info[k]['partner'].sort(key=lambda x: sortkey(x['r']))
    return info

COMBINE_INFO = {
    'skb': dict(
        key='skb', name='SKT·SKB', tag='SKT·SKB', brand='SK브로드밴드', program="알뜰한 결합",
        crumb='SKT·SKB 인터넷 결합', h1='SKT·SKB 인터넷 결합 알뜰폰 요금제 비교',
        kicker='SK브로드밴드 알뜰한 결합 · 요금제 단위 확인',
        officialCount=9, disc_min=4400,
        discount='기가 13,200원 · 기가라이트 500M 11,000원 · 광랜 100M 4,400원 · B tv 이코노미 이상 +1,100원(최대 14,300원) (3년 약정, 부가세 포함)',
        rules=['SKT망 알뜰폰 9개사 공식 · SK브로드밴드 인터넷(1년 이상 약정) + 같은 명의 SKT망 알뜰폰 1회선',
               '개인 명의만 가입 · 인터넷·IPTV와 알뜰폰 명의 동일 · 다른 무선/유무선 결합 상품과 중복 불가',
               '공식 안내에 최소 데이터 용량 기준은 없음 · 제외: 법인·선불·특수통신·M2M(IoT)·데이터 중심·데이터쉐어링·태블릿PC 전용 요금제',
               '사업자·요금제별 결합 대상이 달라 가입 전 해당 알뜰폰 사업자와 SK브로드밴드(106) 확인 필요'],
        partners=['SK세븐모바일(SK텔링크)','KB리브모바일(KB국민은행)','이야기모바일(큰사람커넥트)','아이즈모바일(아이즈비전)','토스모바일','모빙·유니컴즈(유니컴즈)','티플러스(한국케이블텔레콤)','스마텔(SMT)','조이텔(조이모바일)'],
        src='https://www.bworld.co.kr/shop/products/discount/detail/mvno', srcLabel='SK브로드밴드 공식 알뜰한 결합 안내',
        src2='https://www.bworld.co.kr/support/faq/detail?faqId=0000000350', src2Label='SK브로드밴드 알뜰한 결합 FAQ(9개사)',
        hash='#combine?isp=skb',
    ),
    'kt': dict(
        key='kt', name='KT', tag='KT', brand='KT', program='인터넷–MVNO 이동전화 결합',
        crumb='KT 인터넷 결합', h1='KT 인터넷 결합 알뜰폰 요금제 비교',
        kicker='KT 인터넷–MVNO 결합 · 요금제 단위 확인 중',
        officialCount=22, disc_min=3300,
        discount='슈퍼프리미엄 16,500원 · 베이직·에센스·프리미엄·프리미엄플러스 11,000원 · 슬림플러스 9,350원 · 싱글 인터넷 베이직 5,500원 · 슬림 3,300원 (3년 약정, 부가세 포함)',
        rules=['KT망 제휴 알뜰폰 22개사 공식(결합서비스 이용약관 2026-07-31 시행)',
               'KT 인터넷 신규 가입 후 개통 완료일 기준 익월 말까지 결합 신청 · 알뜰폰 후불 1회선 · KT망만',
               '본인·배우자·직계존비속·형제자매·며느리·사위 명의 알뜰폰 가능(가족관계 서류) · KT 홈결합·복지 감면 등 다른 할인과 중복 불가',
               '요금제별 결합 대상 목록은 공개되지 않아, 알뜰픽 수집 데이터에는 요금제 단위 확정 요금제가 0건입니다(추측 미노출 · 확인 중)'],
        partners=['프리티','이지모바일','M모바일(KT엠모바일)','플래시모바일','Well(위너스텔)','모빙(유니컴즈)','니즈모바일','이야기모바일','리브엠(KB리브모바일)','쉐이크모바일','퍼스트모바일','토스모바일','고고모바일','핀다이렉트','티플러스','아이즈모바일','스카이라이프','스마텔','스피츠모바일','에이모바일','아시아모바일','아정당알뜰폰'],
        src='https://shop.kt.com/m/display/olhsPlan.do?plnDispNo=2292', srcLabel='KT 다이렉트샵 알뜰폰 결합 안내',
        src2='https://corp.kt.com/attach/board/BS00000004/10541/%EA%B2%B0%ED%95%A9%EC%84%9C%EB%B9%84%EC%8A%A4+%EC%9D%B4%EC%9A%A9%EC%95%BD%EA%B4%80_20260731.pdf', src2Label='KT 결합서비스 이용약관(2026-07-31)',
        hash='#combine?isp=kt',
    ),
    'uplus': dict(
        key='uplus', name='LG U+', tag='LG U+', brand='LG U+', program='참 쉬운 가족 결합',
        crumb='LG U+ 인터넷 결합', h1='LG U+ 인터넷 결합 알뜰폰 요금제 비교',
        kicker='LG U+ 참 쉬운 가족 결합 · 요금제 단위 확인',
        officialCount=34, disc_min=5500,
        discount='1G 13,200원 · 500M 9,900원 · 100/200M 5,500원 (3년 약정, 부가세 포함) · U+ 휴대폰 결합 시 알뜰폰 1회선당 440원 추가',
        rules=['제휴 알뜰폰 사업자 34곳(법인)의 후불 요금제 중 양사 간 협의된 요금제 · U+ 인터넷 100M 이상 + 본인 또는 가족 알뜰폰',
               '공식 결합 가능 스펙(알뜰폰 파트너스 안내): LTE 15GB+·11GB+일2GB·매일 5GB / 5G 9GB+ 이상 — 더 적은 데이터 요금제는 제외',
               '자회사 알뜰폰(U+유모바일·LG헬로모바일)은 U+ 인터넷과만 결합(2025-05-01 이후 신규·재약정 인터넷) · 법인·단체 제외 · 다른 결합/제휴 할인 중복 불가',
               '사업자마다 실제 결합 가능 요금제가 달라(예: 헬로모바일·유모바일·핀다이렉트·시월모바일 등) 가입 전 사업자와 LG U+(101) 확인 필요'],
        partners=['U+유모바일(미디어로그)','LG헬로모바일(LG헬로비전)','KB리브모바일(KB국민은행)','스마텔','아이즈모바일(아이즈비전)','에이모바일·A모바일(에넥스텔레콤)','에스원안심모바일(에스원)','모빙·유니컴즈(유니컴즈)','이지모바일(코드모바일)','KCTV(KCTV제주방송)','인스모바일(인스코비)','이야기모바일·큰사람','에르엘','아시아모바일(에이프러스)','티플러스(한국케이블텔레콤)','KG모바일(KG모빌리언스)','마블링(마블프로듀스)','핀다이렉트(스테이지파이브)','찬스모바일','시월모바일(시월텔레콤)','토스모바일(머천드코리아)','모나(코나아이)','슈가모바일(씨케이커뮤스트리)','프리티(인스코비 계열)'],
        src='https://www.lguplus.com/benefit-uplus/combined-discount/B200000016', srcLabel='LG U+ 공식 참 쉬운 가족 결합 안내',
        src2='https://www.lguplus.com/benefit-event/ongoing/383', src2Label='LG U+ 알뜰폰 파트너스 인터넷 결합 이벤트(결합 가능 스펙)',
        src3='https://www.uplusmvno.com/benefit/event/detail?mvnopEvetId=EV0000002032', src3Label='알닷 알뜰폰+인터넷 26년 결합 이벤트',
        hash='#combine?isp=uplus',
    ),
}


def itemlist(anchor, list_id, name, rows):
    return {
        '@type': 'ItemList',
        '@id': f"{anchor}#{list_id}",
        'name': name,
        'numberOfItems': len(rows),
        'itemListOrder': 'https://schema.org/ItemListOrderAscending',
        'itemListElement': [
            {
                '@type': 'ListItem',
                'position': i + 1,
                'name': f"{CARRIERS[r[0]]} {r[3]}",
                'url': primary_link(r),
                'description': f"{NET_NAMES[r[1]]} · {r[4]} · 통화 {r[7]} · 월 {won(r[10])}원",
            } for i, r in enumerate(rows)
        ],
    }


def jsonld_for(slug, crumb, title, desc, top50, qa):
    anchor = f"{BASE}{slug}/"
    graph = [
        {
            '@type': 'WebPage', '@id': f"{anchor}#webpage", 'url': anchor, 'name': title,
            'description': desc, 'inLanguage': 'ko-KR', 'dateModified': LASTMOD,
            'isPartOf': {'@type': 'WebSite', 'name': '알뜰픽 (알픽)', 'url': BASE},
        },
        {
            '@type': 'BreadcrumbList', '@id': f"{anchor}#breadcrumb",
            'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
                {'@type': 'ListItem', 'position': 2, 'name': crumb, 'item': anchor},
            ],
        },
        itemlist(anchor, 'top50', f"{crumb} 최저가 TOP {len(top50)} (현재 월 요금 낮은 순)", top50),
        {
            '@type': 'FAQPage', '@id': f"{anchor}#faq",
            'mainEntity': [
                {'@type': 'Question', 'name': q,
                 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in qa
            ],
        },
    ]
    ld = {'@context': 'https://schema.org', '@graph': graph}
    return json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')


def option_tags(r, mask, cap=2):
    ids = r[24] or []
    items = []
    for o in ids:
        em, name, m = OPTS[o][0], OPTS[o][1], OPTS[o][2]
        if not (m & mask):
            continue
        if (em, name) in items:
            continue
        items.append((em, name))
    if not items:
        return ''
    out = ''.join(f'<span class="tag hub">{esc(em)} {esc(name)}</span>' for em, name in items[:cap])
    if len(items) > cap:
        out += f'<span class="tag hub">+{len(items) - cap}</span>'
    return out


def card_html(r, rank, cfg):
    net = NET_CLS[r[1]]
    url = primary_link(r)
    spec = re.sub(r'^월\s+', '', str(r[4])) + ' · ' + str(r[7])
    badge, detail, kind = disc(r)
    if kind == 'life':
        after = '<span class="after life">평생</span>'
    else:
        after = f'<span class="after">{esc(detail)}</span>'
    tags = []
    if r[2] < 2:
        tags.append(f'<span class="tag hub">{TECH[r[2]]}</span>')
    if kind == 'life':
        tags.append('<span class="tag life">평생할인</span>')
    elif kind == 'disc' and badge:
        tags.append(f'<span class="tag disc">{esc(badge)}</span>')
    if r[20] & 4:
        tags.append('<span class="tag hot">선착순·특가</span>')
    if r[13]:
        if cfg.get('mode') == 'payback' and r[15] >= 0:
            tags.append(f'<span class="tag pb">페이백 체감 {won(r[15])}원</span>')
        else:
            tags.append('<span class="tag pb">페이백</span>')
    if r[18]:
        tags.append('<span class="tag hub">허브전용</span>')
    if cfg.get('opt_mask') is not None:
        ot = option_tags(r, cfg['opt_mask'])
        if ot:
            tags.append(ot)
    tag_html = '<div class="tags">' + ''.join(tags) + '</div>' if tags else ''
    tot = total_for(r, 12)
    return (
        '<article class="card">'
        '<div class="c1">'
        f'<span class="rno{" top" if rank <= 3 else ""}">{rank}</span>'
        f'<i class="nd {net}" aria-hidden="true"></i>'
        f'<div class="idwrap"><span class="car">{esc(CARRIERS[r[0]])}</span> · '
        f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(r[3])}</a></div>'
        f'<div class="prwrap"><span class="pr">월 <b>{won(r[10])}</b>원</span></div>'
        '</div>'
        f'<div class="c2"><span class="spec">{esc(spec)}</span>{after}</div>'
        f'{tag_html}'
        f'{cfg["badge_fn"](r) if cfg.get("badge_fn") else ""}'
        f'<div class="c3"><span class="tot">12개월 총 <b>{won(tot)}원</b></span>'
        f'<a class="cta" href="{esc(url)}" target="_blank" rel="noopener noreferrer" data-ap-clk="apply">신청 ↗</a></div>'
        '</article>'
    )




# ---------------- 공통 HTML 셸 ----------------
def _ogdesc(desc):
    return desc if len(desc) <= 140 else desc[:137].rstrip() + '…'

COMBINE_NAV = [
    ('combine', '인터넷 결합', 'all'),
    ('combine/skb', 'SKT·SKB 결합', 'skt'),
    ('combine/uplus', 'LG U+ 결합', 'lgu'),
    ('combine/kt', 'KT 결합', 'kt'),
]

# 검색 유입용 비교·가이드 (/guide/) — scripts/gen_carrier_guide_seo.py와 같은 목록을 유지한다
GUIDE_NAV = [
    ('guide', '알뜰폰 가이드', 'all', '총정리 허브'),
    ('guide/best-2026-12', '12월 최저가 총정리', 'all', '구간별 최저가'),
    ('guide/lifetime-vs-promo', '평생 vs 기간할인', 'all', '차이·계산법'),
    ('guide/unlimited-plans', '무제한 요금제', 'all', '1·3·5·10Mbps'),
    ('guide/budget-under-10k', '1만원 이하', 'all', '월 1만원 이하'),
    ('guide/phone-plus-mvno', '자급제폰+알뜰폰', 'all', '24개월 총액'),
    ('guide/dual-sim', 'eSIM·듀얼심', 'all', 'eSIM 요금제'),
    ('guide/senior-plans', '효도폰·어르신', 'all', '통화 무제한'),
    ('guide/data-10gb', '10GB~15GB 요금제', 'all', '직장인·보통 사용량'),
    ('guide/data-100gb', '100GB 이상 대용량', 'all', '영상·핫스팟'),
    ('guide/5g-mvno', '5G 알뜰폰', 'all', '망·데이터·QoS'),
    ('guide/call-only', '통화 위주·저용량', 'all', '서브폰·업무용'),
    ('guide/under-20k', '1만~2만원대', 'all', '가성비 구간'),
    ('guide/internet-bundle', '인터넷 결합 가이드', 'all', 'SK·KT·LG U+'),
    ('guide/self-activation', '셀프개통 체크리스트', 'all', '유심·eSIM·번호이동'),
]

def _page_href(slug, prefix):
    return prefix + slug + '/'


def xcta_block(prefix, cur_gslug=None):
    """전환 동선 내부 CTA 1블록 — 자급제폰 시세·스펙 비교(홈 #phones)와 핵심 가이드로 보낸다.
    외부·제휴 링크는 넣지 않고 data-ap-clk="guide"로 내부 CTA 클릭만 가볍게 집계한다."""
    out = (f'<a class="xcta-main" href="{prefix}#phones" data-ap-clk="guide">'
           '<b>자급제폰과 같이 바꾸시나요?</b><span>자급제폰 시세·스펙 비교 보기 →</span></a>')
    for gslug, label in (('guide/self-activation', '셀프개통 체크리스트'),
                         ('guide/internet-bundle', '인터넷 결합 가이드')):
        if gslug == cur_gslug:
            continue
        out += f'<a href="{prefix}{gslug}/" data-ap-clk="guide">{label}</a>'
    return f'<section class="xcta" aria-label="다음에 확인할 것">{out}</section>'

def relgrid_html(cur_slug, prefix):
    out = []
    for cslug, cnav, cdot in COMBINE_NAV:
        cur = ' aria-current="page"' if cslug == cur_slug else ''
        out.append(f'<a href="{_page_href(cslug, prefix)}"{cur}><b><span class="dot {cdot}"></span>{esc(cnav)}</b><span>{COMBINE_SUBS[cslug]}</span></a>')
    for p in ALL_PAGES:
        cur = ' aria-current="page"' if p['slug'] == cur_slug else ''
        out.append(f'<a href="{_page_href(p["slug"], prefix)}"{cur}><b><span class="dot {p["dot"]}"></span>{esc(p["nav"])}</b><span>{SUBS[p["slug"]][1]}</span></a>')
    for gslug, gnav, gdot, gsub in GUIDE_NAV:
        cur = ' aria-current="page"' if gslug == cur_slug else ''
        out.append(f'<a href="{_page_href(gslug, prefix)}"{cur}><b><span class="dot {gdot}"></span>{esc(gnav)}</b><span>{esc(gsub)}</span></a>')
    out.append(f'<a href="{prefix}"><b><span class="dot"></span>전체 요금제 비교</b><span>메인 앱 · {N_ALL:,}개 · {N_CAR}개사</span></a>')
    return '<div class="relgrid">' + ''.join(out) + '</div>'

def seo_nav_html():
    items = []
    for cslug, cnav, cdot in COMBINE_NAV:
        items.append(f'    <a href="{cslug}/"><b><span class="dot {cdot}"></span>{esc(cnav)}</b><span>{COMBINE_SUBS[cslug]}</span></a>')
    for p in ALL_PAGES:
        items.append(f'    <a href="{p["slug"]}/"><b><span class="dot {p["dot"]}"></span>{esc(p["nav"])}</b><span>{SUBS[p["slug"]][1]}</span></a>')
    for gslug, gnav, gdot, gsub in GUIDE_NAV:
        items.append(f'    <a href="{gslug}/"><b><span class="dot {gdot}"></span>{esc(gnav)}</b><span>{esc(gsub)}</span></a>')
    return ('<nav class="seo-nav" aria-label="검색어별 알뜰폰 최저가 페이지">\n'
            '    <h2 class="seo-nav-title">검색어별 알뜰폰 최저가</h2>\n'
            '    <div class="seo-nav-grid">\n' + '\n'.join(items) + '\n'
            '    </div>\n'
            '  </nav>\n')

def _xnav(cur_slug, prefix, detail_key=None):
    in_combine = str(cur_slug).startswith('combine')
    out = []
    for cslug, cnav, cdot in COMBINE_NAV:
        cur = ' aria-current="page"' if cslug == cur_slug else ''
        if not in_combine:
            href = prefix + cslug + '/'
        elif detail_key:
            href = '../' if cslug == 'combine' else '../' + cslug.split('/')[1] + '/'
        else:
            href = './' if cslug == 'combine' else cslug.split('/')[1] + '/'
        out.append(f'<a href="{href}"{cur}>{esc(cnav)}</a>')
    return '<nav class="xnav" aria-label="인터넷 결합 페이지 이동">' + ''.join(out) + '</nav>'

def html_shell(title, desc, keywords, canonical, robots, ld_json, prefix, body_html, footer_extra=''):
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
<meta name="author" content="알뜰픽">
<meta name="keywords" content="{esc(keywords)}">
<link rel="canonical" href="{canonical}">
<meta name="theme-color" content="#1E3A8A">
<meta name="theme-color" content="#0B1220" media="(prefers-color-scheme: dark)">
<link rel="icon" href="{FAVICON}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="알뜰픽 (알픽)">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(_ogdesc(desc))}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{BASE}og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="알뜰픽 — 알뜰폰 요금제 비교">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(_ogdesc(desc))}">
<meta name="twitter:image" content="{BASE}og.png">
<meta name="twitter:image:alt" content="알뜰픽 — 알뜰폰 요금제 비교">
<script type="application/ld+json">{ld_json}</script>
<style>
{CSS}
</style>
{GA_SNIPPET}
{ABACUS_SNIPPET}
{AP_CLICK_SNIPPET}
</head>
<body>
{body_html}
</body>
</html>
"""

FOOTER_HTML = """  <footer>
    <p><b>알뜰픽 (알픽)</b> — 알뜰요금제·평생요금제 최저가 비교 · 요금 데이터 기준일 {datadate} · 결합 정보 확인일 {combdate}</p>
    <p>데이터: 알뜰폰허브·모요·알닷·폰비·세모통·우체국 알뜰폰·SK세븐모바일 공식·KT엠모바일 공식 공개 데이터와 각 사 공식 안내.</p>
    <p>가격·혜택·결합 조건은 변동될 수 있으니 가입 전 각 통신사 공식 채널에서 확인하세요. 최종 결합 조건은 각 통신사 공식 페이지에서 확인해야 하며, 알뜰픽은 통신사·플랫폼과 제휴 관계가 없습니다.</p>
    <p class="srcnote">현재 월 요금은 통신사 표시 할인가(페이백 미반영)이며, ‘12개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함합니다. 인터넷 결합 정보는 통신사 공식 안내 기준(확인일 {combdate})이며, 요금제 단위 결합 여부는 가입 전 사업자 확인이 필요합니다.</p>
    <div class="footlinks">{footer_links}</div>
  </footer>"""

def footer_links(prefix):
    return (f'<a href="{prefix}about.html">사이트 소개</a><a href="{prefix}privacy.html">개인정보처리방침</a>'
            f'<a href="{prefix}sitemap.xml">사이트맵</a>'
            f'<a href="{prefix}combine/">인터넷 결합 찾기</a>'
            f'<a href="{prefix}combine/skb/">SKT·SKB 결합</a>'
            f'<a href="{prefix}combine/uplus/">LG U+ 결합</a>'
            f'<a href="{prefix}combine/kt/">KT 결합</a>'
            f'<a href="{prefix}carriers/">통신사별 최저가</a>'
            f'<a href="{prefix}guide/">알뜰폰 가이드</a>')

def jsonld_page(anchor, name, desc, crumbs, list_obj, qa):
    graph = [
        {
            '@type': 'WebPage', '@id': f"{anchor}#webpage", 'url': anchor, 'name': name, 'description': desc,
            'inLanguage': 'ko-KR', 'dateModified': LASTMOD,
            'isPartOf': {'@type': 'WebSite', 'name': '알뜰픽 (알픽)', 'url': BASE},
            'primaryImageOfPage': {'@type': 'ImageObject', 'url': f"{BASE}og.png", 'width': 1200, 'height': 630},
            'breadcrumb': {'@id': f"{anchor}#breadcrumb"},
        },
        {'@type': 'BreadcrumbList', '@id': f"{anchor}#breadcrumb", 'itemListElement': crumbs},
        list_obj,
        {'@type': 'FAQPage', '@id': f"{anchor}#faq", 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in qa
        ]},
    ]
    return json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False).replace('</', '<\\/')

def build_landing_page(cfg):
    slug = cfg['slug']
    rows = SUBS[slug][0]
    assert len(rows) > 0, slug
    n = len(rows); minp = rows[0][10]
    ncar = len({r[0] for r in rows})
    topn = min(50, n)
    top50 = rows[:topn]
    title = f"{cfg['h1']} ({n:,}개) | 알뜰픽"
    desc = cfg['desc'].format(n=n, min=minp)
    qa = faq_for(cfg, rows, ncar)
    anchor = f"{BASE}{slug}/"
    crumbs = [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': cfg['crumb'], 'item': anchor},
    ]
    ld = jsonld_page(anchor, title, desc, crumbs, itemlist(anchor, 'top50', f"{cfg['crumb']} 최저가 TOP {len(top50)} (현재 월 요금 낮은 순)", top50), qa)
    intro = intro_for(slug, rows, ncar)
    lead_txt = cfg['lead'].format(n=n) if '{n' in cfg['lead'] else cfg['lead']
    table_h2 = f"{cfg['label']} 최저가 TOP {topn}"
    note = (f"{esc(cfg['label'])} {n:,}개 중 현재 월 요금이 낮은 순서로 {topn}개입니다. 같은 가격이면 데이터가 많은 순서이고, "
            "‘12개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함합니다.")
    cards = ''.join(card_html(r, i + 1, cfg) for i, r in enumerate(top50))
    extra_section = ''
    if cfg.get('carriers'):
        best_by_car = {}
        for r in rows:
            c = r[0]
            if c not in best_by_car:
                best_by_car[c] = r
        best_rows = sorted(best_by_car.values(), key=sortkey)
        ccards = ''.join(card_html(r, i + 1, cfg) for i, r in enumerate(best_rows))
        extra_section = (f'<section id="carrier-best"><h2 class="sec-h2">알뜰폰 통신사 {ncar}곳 최저가 요금제</h2>'
                         f'<p class="note">통신사마다 현재 월 요금이 가장 낮은 요금제 1개씩 골라 싼 순서로 {ncar}개사를 정리했습니다. 같은 가격이면 데이터가 많은 순서입니다.</p>'
                         f'<div class="plist" role="list" aria-label="알뜰폰 통신사별 최저가 요금제">{ccards}</div></section>')
    faq_html = ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in qa)
    hmeta = f"{n:,}개 · {won(minp)}원~ · {ncar}개사 · {DATADATE} 기준"
    body = f"""<header class="hd">
  <div class="hd-in">
    <a class="logo" href="../">알뜰픽</a>
    <span class="hd-meta">{esc(cfg['crumb'])} · {n:,}개</span>
  </div>
</header>

<main class="wrap">
  <nav class="crumb" aria-label="위치"><a href="../">알뜰픽</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">{esc(cfg['crumb'])}</span></nav>
  <div class="phead">
    <span class="kicker">{esc(cfg['kicker'])}</span>
    <h1>{esc(cfg['h1'])}</h1>
    <p class="lead">{esc(lead_txt)}</p>
    <p class="hmeta">{esc(hmeta)}</p>
    <a class="maincta" href="../">알뜰픽 메인 앱에서 조건별로 비교하기 →</a>
    {_xnav(slug, '../')}
  </div>

  <section class="summary" aria-label="요약 수치">
    <div class="tiles">
      <div class="tile"><div class="tl">{esc(cfg['label'])}</div><div class="tv">{n:,}개</div><div class="ts">{ncar}개사 · 최저 {won(minp)}원~</div></div>
      <div class="tile"><div class="tl">최저 월 요금</div><div class="tv">{won(minp)}원</div><div class="ts">{esc(CARRIERS[rows[0][0]])} {esc(rows[0][3])[:26]}</div></div>
      <div class="tile"><div class="tl">참여 통신사</div><div class="tv">{ncar}곳</div><div class="ts">전체 {N_CAR}곳 중</div></div>
      <div class="tile"><div class="tl">기준일</div><div class="tv">{DATADATE}</div><div class="ts">수집·중복 병합 기준</div></div>
    </div>
  </section>

  <section class="intro" aria-label="요약 설명">
    {intro}
  </section>

  {extra_section}

  <section id="ranking"><h2 class="sec-h2">{esc(table_h2)}</h2><p class="note">{note}</p><div class="plist" role="list" aria-label="현재 월 요금이 낮은 순서로 정리한 알뜰폰 요금제 TOP {topn}">{cards}</div></section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html}
  </section>

  {xcta_block('../')}

  <nav class="related" aria-label="검색어별 알뜰폰 최저가">
    <h2 class="sec-h2">검색어별 알뜰폰 최저가</h2>
    {relgrid_html(slug, '../')}
  </nav>

{FOOTER_HTML.format(datadate=DATADATE, lastmod=LASTMOD, combdate=COMB_DATE, footer_links=footer_links('../'))}
</main>"""
    return html_shell(title, desc, cfg['keywords'], anchor, 'index, follow', ld, '../', body)

def build_carriers_placeholder(): pass



# ---------------- 인터넷 결합 페이지 ----------------
COMBINE_SUBS = {}
COMB = {}

def _combine_badge(key, rec_by_id):
    tag = COMBINE_INFO[key]['tag']
    def fn(r):
        rec = rec_by_id.get(id(r))
        if not rec:
            return ''
        if not rec['conf']:
            return f'<div class="inetline op">🔗 [{esc(tag)}] 사업자 공식 결합 대상 · 요금제 단위 확인 필요</div>'
        tx = ' '.join(rec['texts'])
        nm = str(r[3] or '')
        if '53만원' in tx: s = '최대 53만원 상품권'
        elif '104만원' in tx: s = '최대 104만원 혜택'
        elif '95만원' in tx: s = '최대 95만원 이상 혜택'
        elif 'SK브로드밴드' in tx: s = 'SK브로드밴드 결합 할인'
        elif DED_NAME_RE.search(nm): s = '인터넷 결합 전용 요금제'
        elif '상품권 증정 요금제' in tx: s = '결합 상품권 증정 요금제'
        else: s = '공식 결합 요금제'
        return f'<div class="inetline">🔗 [{esc(tag)}] 공식 결합 요금제 · {esc(s)}</div>'
    return fn

def _tiles(key, recs):
    ci = COMBINE_INFO[key]
    n = len(recs)
    minp = recs[0]['r'][10] if recs else None
    ncar = len({x['r'][0] for x in recs})
    maxdisc = {'skb': '13,200', 'kt': '16,500', 'uplus': '13,200'}[key]
    if n:
        t1 = f'<div class="tile"><div class="tl">요금제 단위 확인</div><div class="tv">{n:,}개</div><div class="ts">{ncar}개사 · 최저 {won(minp)}원~</div></div>'
    else:
        t1 = '<div class="tile"><div class="tl">요금제 단위 확인</div><div class="tv">확인 중</div><div class="ts">공식 제휴사 22개사 · 요금제별 목록 비공개</div></div>'
    t2 = f'<div class="tile"><div class="tl">인터넷 요금 할인</div><div class="tv">월 최대 {maxdisc}원</div><div class="ts">3년 약정 · 부가세 포함</div></div>'
    t3 = f'<div class="tile"><div class="tl">공식 제휴 알뜰폰</div><div class="tv">{ci["officialCount"]}곳</div><div class="ts">통신사 공식 안내 기준</div></div>'
    t4 = f'<div class="tile"><div class="tl">확인 기준일</div><div class="tv">{COMB_DATE}</div><div class="ts">요금 데이터 {DATADATE} 수집</div></div>'
    return f'<div class="tiles">{t1}{t2}{t3}{t4}</div>'

def _partner_block(key):
    ci = COMBINE_INFO[key]
    lis = ''.join(f'<li>{esc(p)}</li>' for p in ci['partners'])
    more = ''
    if key == 'uplus':
        more = '<p class="small">표기한 24개 브랜드 외에도 공식 안내의 제휴 법인 목록(34곳)이 있으며, 실제 결합 대상은 사업자·요금제별로 다릅니다.</p>'
    return (f'<div class="box"><h3>{esc(ci["name"])} 공식 제휴 알뜰폰 안내</h3>'
            f'<p class="small">통신사 공식 안내에 적힌 제휴사·브랜드입니다. 사업자 이름이 있어도 개별 요금제 결합 여부는 다를 수 있습니다.</p>'
            f'<ul style="margin-top:6px">{lis}</ul>{more}</div>')

def _rules_box(key):
    ci = COMBINE_INFO[key]
    lis = ''.join(f'<li>{esc(x)}</li>' for x in ci['rules'])
    srcs = f'<a href="{esc(ci["src"])}" target="_blank" rel="noopener noreferrer">{esc(ci["srcLabel"])} ↗</a>'
    if ci.get('src2'):
        srcs += f' · <a href="{esc(ci["src2"])}" target="_blank" rel="noopener noreferrer">{esc(ci["src2Label"])} ↗</a>'
    if ci.get('src3'):
        srcs += f' · <a href="{esc(ci["src3"])}" target="_blank" rel="noopener noreferrer">{esc(ci["src3Label"])} ↗</a>'
    return (f'<div class="box gold"><h3>{esc(ci["name"])} {esc(ci["program"])} · 공식 결합 조건</h3>'
            f'<ul>{lis}</ul>'
            f'<p><b>인터넷 요금 할인(3년 약정)</b>: {esc(ci["discount"])}</p>'
            f'<p class="small">공식 안내: {srcs}</p></div>')

def _combine_faq(key, recs):
    ci = COMBINE_INFO[key]
    n = len(recs); ncar = len({x['r'][0] for x in recs})
    qa = []
    if key == 'uplus':
        if n:
            qa.append(('LG U+ 인터넷 결합 알뜰폰 요금제는 몇 개인가요?',
                       f'요금제 단위로 공식 확인되고 공식 최소 스펙을 충족한 요금제가 {n:,}개({ncar}개사)입니다({COMB_DATE} 기준). 알뜰픽이 수집한 전체 요금제 {N_ALL:,}개 중입니다.'))
            best = recs[0]['r']
            qa.append(('LG U+ 인터넷 결합 요금제 중 가장 싼 곳은?',
                       f'{CARRIERS[best[0]]} {best[3]} 월 {won(best[10])}원입니다. {best[4]} · 통화 {best[7]} ({COMB_DATE} 기준). 실제 결합 가능 여부는 사업자와 LG U+에 확인하세요.'))
        qa.append(('LG U+ 인터넷 결합 할인은 얼마인가요?',
                   '참 쉬운 가족 결합 기준 인터넷 요금에서 3년 약정·부가세 포함 100/200M 5,500원, 500M 9,900원, 1G 13,200원이 할인됩니다. 2년 약정은 50%, 1년 약정은 25%가 적용되고, U+ 휴대폰을 함께 결합하면 알뜰폰 1회선당 440원이 U+ 휴대폰 요금에서 추가 할인됩니다. 알뜰폰 요금 자체는 할인되지 않습니다.'))
        qa.append(('어떤 알뜰폰 요금제가 LG U+ 인터넷과 결합되나요?',
                   'LG U+가 안내한 알뜰폰 파트너스 결합 가능 스펙은 LTE 15GB+·11GB+일2GB·매일 5GB, 5G 9GB+ 이상입니다. 이보다 데이터가 적은 요금제는 제외될 수 있고, 사업자마다 협의된 요금제가 다릅니다. 이 페이지에는 요금제 단위 결합 확인 문구가 있고 공식 스펙을 충족한 요금제만 담았으며, 공식 제휴사 전체 요금제는 알뜰픽 앱의 ‘공식 제휴사 요금제까지 넓혀 보기’에서 ‘요금제 단위 확인 필요’로 따로 볼 수 있습니다.'))
        qa.append(('LG U+ 인터넷 결합은 어떻게 신청하나요?',
                   'U+ 인터넷(100M 이상)과 알뜰폰을 개통한 뒤 LG U+ 고객센터(101) 또는 U+one 앱에서 참 쉬운 가족 결합을 신청합니다. 자회사 알뜰폰(U+유모바일·LG헬로모바일)은 인터넷 신규·재약정 익월 말까지 결합해야 합니다. 법인·단체 고객은 제외되며 다른 결합·제휴 할인과 중복되지 않습니다.'))
    elif key == 'skb':
        if n:
            best = recs[0]['r']
            qa.append(('SKT·SKB 인터넷 결합 알뜰폰 요금제는 몇 개인가요?',
                       f'SK브로드밴드 알뜰한 결합 대상으로 요금제 단위 확인 문구가 있는 SKT망 알뜰폰 요금제가 {n:,}개({ncar}개사)입니다({COMB_DATE} 기준). 알뜰픽 전체 요금제 {N_ALL:,}개 중입니다.'))
            qa.append(('SKT·SKB 인터넷 결합 요금제 중 가장 싼 곳은?',
                       f'{CARRIERS[best[0]]} {best[3]} 월 {won(best[10])}원입니다. {best[4]} · 통화 {best[7]} ({COMB_DATE} 기준). 할인 기간이 끝나면 정가로 오르므로 12개월 총액과 실제 결합 가능 여부를 사업자에 확인하세요.'))
        qa.append(('SK브로드밴드 알뜰한 결합 할인은 얼마인가요?',
                   'SKT망 알뜰폰 1회선과 SK브로드밴드 인터넷 1회선을 같은 개인 명의로 결합하면 인터넷 요금에서 3년 약정·부가세 포함 기가 13,200원, 기가라이트 500M 11,000원, 광랜 100M 4,400원이 할인됩니다. B tv 이코노미 이상을 함께 쓰면 1,100원이 추가돼 최대 월 14,300원입니다. 알뜰폰 요금 할인은 없습니다.'))
        qa.append(('SKT·SKB 결합에서 제외되는 요금제는?',
                   '법인·선불전화·특수통신·M2M(IoT)·데이터 중심·데이터쉐어링·태블릿PC 전용 요금제는 결합에서 제외됩니다. 공식 안내에 최소 데이터 용량 기준은 없지만 요금제별로 결합 대상이 달라, 가입 전 해당 알뜰폰 사업자와 SK브로드밴드에 꼭 확인해야 합니다.'))
        qa.append(('SK브로드밴드 알뜰한 결합 신청 조건은?',
                   '인터넷을 1년 이상 신규 약정하거나 재약정해야 하고, 인터넷·IPTV와 알뜰폰 명의가 같은 개인이어야 합니다. 다른 무선·유무선 결합 상품과 중복 가입할 수 없으며, 알뜰폰을 해지하거나 결합 대상이 아닌 요금제로 바꾸면 할인이 중단됩니다.'))
    else:  # kt
        qa.append(('KT 인터넷 결합 알뜰폰 요금제는 몇 개인가요?',
                   f'요금제 단위로 결합이 확인된 요금제는 현재 0건입니다({COMB_DATE} 확인). KT는 요금제별 결합 대상 목록을 공개하지 않아 추측으로 넣지 않았고, 공식 제휴 22개사와 결합 조건만 확인된 상태입니다.'))
        qa.append(('KT 인터넷–MVNO 결합 할인은 얼마인가요?',
                   '3년 약정·부가세 포함 인터넷 슈퍼프리미엄 16,500원, 베이직·에센스·프리미엄·프리미엄플러스 11,000원, 슬림플러스 9,350원, 싱글 인터넷 베이직 5,500원, 슬림 3,300원입니다. 2년 약정은 1/2, 1년 약정은 1/4이 적용되며 알뜰폰 요금 자체는 할인되지 않습니다.'))
        qa.append(('KT 인터넷 결합 조건과 신청 기한은?',
                   'KT망 알뜰폰 제휴 22개사 후불 1회선이 대상이며, KT 인터넷을 신규 가입하고 개통 완료일 기준 익월 말까지 결합해야 합니다. 이미 쓰던 인터넷이나 재약정 인터넷은 대상이 아닙니다. KT 홈결합·복지 감면 등 다른 할인과는 중복되지 않고, 결합 신청은 해당 알뜰폰 사업자 고객센터에서 합니다.'))
        qa.append(('어떤 KT망 알뜰폰이 공식 제휴사인가요?',
                   'KT 결합서비스 이용약관(2026-07-31 시행) 기준 제휴 알뜰폰 브랜드는 프리티, 이지모바일, M모바일(KT엠모바일), 플래시모바일, Well(위너스텔), 모빙, 니즈모바일, 이야기모바일, 리브엠, 쉐이크모바일, 퍼스트모바일, 토스모바일, 고고모바일, 핀다이렉트, 티플러스, 아이즈모바일, 스카이프라이프·스카이라이프, 스마텔, 스피츠모바일, 에이모바일, 아시아모바일, 아정당알뜰폰 22곳입니다. 사업자별로 결합 가능 시점과 대상 요금제가 다르므로 해당 사업자에 확인하세요.'))
        qa[3] = ('어떤 KT망 알뜰폰이 공식 제휴사인가요?',
                 'KT 결합서비스 이용약관(2026-07-31 시행) 기준 제휴 알뜰폰 브랜드는 프리티, 이지모바일, M모바일(KT엠모바일), 플래시모바일, Well(위너스텔), 모빙, 니즈모바일, 이야기모바일, 리브엠, 쉐이크모바일, 퍼스트모바일, 토스모바일, 고고모바일, 핀다이렉트, 티플러스, 아이즈모바일, 스카이라이프, 스마텔, 스피츠모바일, 에이모바일, 아시아모바일, 아정당알뜰폰 22곳입니다. 사업자별로 결합 가능 시점과 대상 요금제가 다르므로 해당 사업자에 확인하세요.')
    return qa

def build_combine_detail(key):
    ci = COMBINE_INFO[key]
    recs = COMB[key]['strict']
    n = len(recs)
    topn = min(50, n)
    top = recs[:topn]
    rec_by_id = {id(x['r']): x for x in recs}
    anchor = f"{BASE}combine/{key}/"
    prefix = '../../'
    if key == 'uplus':
        title = f"LG U+ 인터넷 결합 알뜰폰 요금제 비교 ({n:,}개·최저 {won(recs[0]['r'][10])}원) | 알뜰픽"
        desc = (f"LG U+ 인터넷(참 쉬운 가족 결합)과 요금제 단위로 공식 확인된 알뜰폰 요금제 {n:,}개를 최저가순으로 정리. "
                f"최저 월 {won(recs[0]['r'][10])}원부터, 공식 스펙(LTE 11GB+·매일 5GB / 5G 9GB+)과 인터넷 요금 할인(100M 5,500원·500M 9,900원·1G 13,200원)을 함께 확인하세요.")
        robots = 'index, follow'
    elif key == 'skb':
        title = f"SKT·SKB 인터넷 결합 알뜰폰 요금제 비교 ({n:,}개·최저 {won(recs[0]['r'][10])}원) | 알뜰픽"
        desc = (f"SK브로드밴드 인터넷(알뜰한 결합)과 요금제 단위로 공식 확인된 SKT망 알뜰폰 요금제 {n:,}개를 최저가순으로 정리. "
                f"최저 월 {won(recs[0]['r'][10])}원부터, 인터넷 요금 할인(100M 4,400원·500M 11,000원·1G 13,200원)과 제외 요금제 조건을 확인하세요.")
        robots = 'index, follow'
    else:
        title = f"KT 인터넷 결합 알뜰폰 요금제 비교 (요금제 단위 확인 중) | 알뜰픽"
        desc = ("KT 인터넷–MVNO 이동전화 결합 공식 조건 정리. KT망 제휴 알뜰폰 22개사, 인터넷 요금 할인(500M·1G 11,000원·슈퍼프리미엄 16,500원), "
                "신규 가입 후 익월 말까지·1회선 제한. 요금제 단위 확정 목록은 확인 중입니다.")
        robots = 'noindex, follow'
    qa = _combine_faq(key, recs)
    if n:
        list_obj = itemlist(anchor, 'top50', f"{ci['name']} 인터넷 결합 확인 요금제 TOP {topn}", [x['r'] for x in top])
    else:
        list_obj = {
            '@type': 'ItemList', '@id': f"{anchor}#partners", 'name': 'KT 인터넷 결합 공식 제휴 알뜰폰 22개사',
            'numberOfItems': len(ci['partners']),
            'itemListElement': [{'@type': 'ListItem', 'position': j + 1, 'name': p} for j, p in enumerate(ci['partners'])],
        }
    crumbs = [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '인터넷 결합', 'item': f"{BASE}combine/"},
        {'@type': 'ListItem', 'position': 3, 'name': ci['crumb'], 'item': anchor},
    ]
    ld = jsonld_page(anchor, title, desc, crumbs, list_obj, qa)
    if n:
        lead = (f"{ci['name']} 인터넷({ci['program']})과 요금제 단위로 공식 확인된 알뜰폰 요금제 {n:,}개를 현재 월 요금이 싼 순서로 정리했습니다. "
                f"요금제마다 표시된 결합 표기를 함께 확인하고, 최종 결합 여부는 가입 전 사업자와 통신사에 확인하세요.")
        hmeta = f"요금제 단위 확인 {n:,}개 · {won(recs[0]['r'][10])}원~ · {len({x['r'][0] for x in recs})}개사 · {COMB_DATE} 확인"
        cfg = dict(card_badge=1, badge_fn=_combine_badge(key, rec_by_id))
        cards = ''.join(card_html(x['r'], j + 1, cfg) for j, x in enumerate(top))
        note = (f"요금제 단위로 공식 결합이 확인되고 공식 최소 스펙을 충족한 {n:,}개 중 현재 월 요금이 낮은 순서로 {topn}개입니다. "
                f"같은 가격이면 데이터가 많은 순서이며, ‘12개월 총액’은 할인 종료 후 정가와 확인된 유심비(1회)를 포함합니다.")
        if n > topn:
            note += f" 전체 {n:,}개는 알뜰픽 메인 앱의 ‘인터넷 결합’ 탭에서 {ci['name']}를 선택해 볼 수 있습니다."
        ranking = (f'<section id="ranking"><h2 class="sec-h2">{esc(ci["name"])} 인터넷 결합 확인 요금제 TOP {topn}</h2>'
                   f'<p class="note">{esc(note)}</p>'
                   f'<div class="plist" role="list" aria-label="{esc(ci["name"])} 인터넷 결합 확인 요금제 최저가순">{cards}</div></section>')
    else:
        lead = ("KT 인터넷(인터넷–MVNO 이동전화 결합)의 공식 제휴 알뜰폰 22개사와 할인 조건을 정리했습니다. "
                "요금제 단위 결합 대상 목록은 공개되지 않아, 알뜰픽 수집 데이터에는 요금제 단위로 확정된 요금제가 아직 없습니다. "
                "초저가·특가 요금제를 추측으로 ‘결합 가능’ 처리하지 않았습니다.")
        hmeta = f"요금제 단위 확인 0건 · 공식 제휴사 {ci['officialCount']}곳 · {COMB_DATE} 확인"
        ranking = ('<section id="ranking"><h2 class="sec-h2">KT 인터넷 결합 공식 제휴 알뜰폰 22개사</h2>'
                   '<div class="box warn"><h3>요금제 단위 결합 목록은 확인 중입니다</h3>'
                   '<p>KT는 제휴 알뜰폰 사업자별로 결합 가능 요금제 목록을 공개하지 않습니다. 사업자 이름만으로 초저가·특화 요금제를 결합 가능하다고 표시하지 않기 위해, 요금제 단위 확인 문구가 있는 요금제만 기본 목록에 넣습니다(현재 0건).</p>'
                   '<p class="small">알뜰픽 메인 앱의 ‘인터넷 결합’ 탭에서 KT를 고르고 ‘공식 제휴사 요금제까지 넓혀 보기’를 누르면 제휴 22개사 KT망 요금제를 ‘요금제 단위 확인 필요’로 확인할 수 있습니다.</p>'
                   '<div class="ctabox"><a href="../../#combine?isp=kt" data-ap-clk="combine">알뜰픽 앱에서 KT 제휴사 요금제 보기 →</a></div></div>'
                   + _partner_block('kt') + '</section>')
    faq_html = ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in qa)
    body = f"""<header class="hd">
  <div class="hd-in">
    <a class="logo" href="{prefix}">알뜰픽</a>
    <span class="hd-meta">{esc(ci['crumb'])} · {'확인 중' if not n else f'{n:,}개'}</span>
  </div>
</header>

<main class="wrap">
  <nav class="crumb" aria-label="위치"><a href="{prefix}">알뜰픽</a><span class="sep" aria-hidden="true">›</span><a href="../">인터넷 결합</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">{esc(ci['crumb'])}</span></nav>
  <div class="phead">
    <span class="kicker">{esc(ci['kicker'])}</span>
    <h1>{esc(ci['h1'])}</h1>
    <p class="lead">{esc(lead)}</p>
    <p class="hmeta">{esc(hmeta)}</p>
    <div class="ctabox"><a href="{prefix}{ci['hash']}" data-ap-clk="combine">알뜰픽 앱에서 {esc(ci['name'])} 결합 요금제 보기 →</a><a class="sub" href="../" data-ap-clk="combine">인터넷 결합 전체 보기</a></div>
    {_xnav('combine/' + key, prefix, detail_key=key)}
  </div>

  <section class="summary" aria-label="요약 수치">
    {_tiles(key, recs)}
  </section>

  <section class="rules" aria-label="공식 결합 조건">
    {_rules_box(key)}
    {_partner_block(key) if n else ''}
  </section>

  {ranking}

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html}
  </section>

  <section class="disclaimer">
    <div class="box"><h3>꼭 확인하세요</h3>
      <p class="small">이 페이지의 결합 정보는 {COMB_DATE} 기준 각 통신사·알뜰폰 공식 안내에서 확인한 사실만 담았습니다. 요금·혜택·결합 조건은 수시로 바뀌고, 같은 사업자라도 요금제별로 결합 대상이 다릅니다. 최종 결합 조건은 가입 전 각 통신사 공식 페이지와 해당 알뜰폰 사업자 고객센터에서 확인하세요.</p>
    </div>
  </section>

  {xcta_block(prefix)}

  <nav class="related" aria-label="검색어별 알뜰폰 최저가">
    <h2 class="sec-h2">검색어별 알뜰폰 최저가</h2>
    {relgrid_html('combine/' + key, prefix)}
  </nav>

{FOOTER_HTML.format(datadate=DATADATE, lastmod=LASTMOD, combdate=COMB_DATE, footer_links=footer_links(prefix))}
</main>"""
    kw = {'uplus': 'LG U+ 인터넷 결합 알뜰폰, LG U+ 인터넷 결합 요금제, 참 쉬운 가족 결합 알뜰폰, U+ 인터넷 결합, 알뜰폰 인터넷 결합, 알뜰폰 결합 요금제, 알뜰픽',
          'skb': 'SKT SK브로드밴드 인터넷 결합 알뜰폰, SK브로드밴드 알뜰한 결합, SKT 인터넷 결합 알뜰폰, SKB 인터넷 결합, 알뜰폰 인터넷 결합, 알뜰폰 결합 요금제, 알뜰픽',
          'kt': 'KT 인터넷 결합 알뜰폰, KT 인터넷 MVNO 결합, KT 알뜰폰 인터넷 결합, KT 인터넷 결합 요금제, 알뜰폰 인터넷 결합, 알뜰픽'}[key]
    return html_shell(title, desc, kw, anchor, robots, ld, prefix, body)

def build_combine_hub():
    anchor = f"{BASE}combine/"
    prefix = '../'
    nU = len(COMB['uplus']['strict']); nS = len(COMB['skb']['strict']); nK = len(COMB['kt']['strict'])
    title = f"알뜰폰 인터넷 결합 요금제 비교 — LG U+·SKT·SKB·KT ({nU + nS:,}개 확인) | 알뜰픽"
    desc = (f"집 인터넷(LG U+·SKT·SKB·KT)과 요금제 단위로 공식 확인된 알뜰폰 인터넷 결합 요금제를 모았습니다. "
            f"LG U+ {nU:,}개·SKT·SKB {nS:,}개 확인, KT는 요금제 단위 확인 중. 인터넷 요금 할인·최소 데이터 스펙·제외 조건까지 정리.")
    qa = [
        ('알뜰폰도 집 인터넷과 결합할 수 있나요?',
         '통신 3사 모두 알뜰폰 인터넷 결합 상품이 있습니다. SK브로드밴드는 SKT망 알뜰폰 9개사와 알뜰한 결합, KT는 KT망 제휴 22개사와 인터넷–MVNO 이동전화 결합, LG U+는 제휴 알뜰폰 후불 요금제와 참 쉬운 가족 결합을 제공합니다. 할인은 알뜰폰 요금이 아니라 인터넷 요금에서 빠집니다.'),
        ('인터넷 통신사별 할인 금액은 얼마인가요?',
         '3년 약정 기준 SK브로드밴드는 기가 13,200원·기가라이트 500M 11,000원·광랜 100M 4,400원(B tv 추가 1,100원), KT는 슈퍼프리미엄 16,500원·베이직·에센스 등 11,000원·슬림 3,300원, LG U+는 1G 13,200원·500M 9,900원·100/200M 5,500원입니다. 2년 약정은 절반, 1년 약정은 1/4 수준입니다.'),
        ('왜 사업자 이름만으로 모든 초저가 요금제를 결합 가능으로 넣지 않았나요?',
         '인터넷 결합은 사업자 제휴와 함께 요금제별 협의·최소 데이터 스펙(예: LG U+는 LTE 11GB+·매일 5GB / 5G 9GB+ 이상), 제외 유형(선불·법인·데이터쉐어링·태블릿·M2M 등) 조건이 붙습니다. 알뜰픽은 요금제 단위 확인 문구가 있는 요금제만 기본 노출하고, 공식 제휴사 전체 요금제는 앱의 ‘공식 제휴사 요금제까지 넓혀 보기’에서 ‘요금제 단위 확인 필요’로 구분해 보여줍니다.'),
        ('결합은 어떻게 신청하나요?',
         'SK브로드밴드는 신규 가입 상담 또는 고객센터(106), KT는 해당 알뜰폰 사업자 고객센터(KT 인터넷 개통 익월 말까지), LG U+는 고객센터(101) 또는 U+one 앱에서 신청합니다. 신청 전 내 알뜰폰 요금제가 실제 결합 대상인지 사업자에 확인하세요.'),
    ]
    list_obj = {
        '@type': 'ItemList', '@id': f"{anchor}#isp", 'name': '집 인터넷별 알뜰폰 결합 요금제',
        'numberOfItems': 3,
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'SKT·SKB 인터넷 결합 알뜰폰 요금제', 'url': f'{BASE}combine/skb/', 'description': f'SK브로드밴드 알뜰한 결합 · 요금제 단위 확인 {nS:,}개'},
            {'@type': 'ListItem', 'position': 2, 'name': 'LG U+ 인터넷 결합 알뜰폰 요금제', 'url': f'{BASE}combine/uplus/', 'description': f'LG U+ 참 쉬운 가족 결합 · 요금제 단위 확인 {nU:,}개'},
            {'@type': 'ListItem', 'position': 3, 'name': 'KT 인터넷 결합 알뜰폰 요금제', 'url': f'{BASE}combine/kt/', 'description': 'KT 인터넷–MVNO 결합 · 요금제 단위 확인 중'},
        ],
    }
    crumbs = [
        {'@type': 'ListItem', 'position': 1, 'name': '알뜰픽', 'item': BASE},
        {'@type': 'ListItem', 'position': 2, 'name': '인터넷 결합', 'item': anchor},
    ]
    ld = jsonld_page(anchor, title, desc, crumbs, list_obj, qa)
    cards_data = [
        ('skb', 'SKT · SKB', 'skt', "SK브로드밴드 '알뜰한 결합'", f'{nS:,}개', 'SKT망 알뜰폰 9개사 · 인터넷 요금 월 최대 13,200원 할인(B tv 포함 14,300원) · 1년 이상 약정·동일 명의', 'skb/'),
        ('uplus', 'LG U+', 'lgu', "LG U+ '참 쉬운 가족 결합'", f'{nU:,}개', '제휴 알뜰폰 34개 법인 · 인터넷 요금 월 최대 13,200원 할인 · 공식 스펙 LTE 11GB+·매일 5GB / 5G 9GB+', 'uplus/'),
        ('kt', 'KT', 'kt', 'KT 인터넷–MVNO 이동전화 결합', '요금제 확인 중', 'KT망 제휴 22개사 · 인터넷 요금 월 최대 16,500원 할인 · 신규 가입 후 익월 말까지·1회선', 'kt/'),
    ]
    ispcards = '<div class="ispcards">' + ''.join(
        f'<a class="ispcard" href="{href}" data-ap-clk="combine"><span class="ih"><span class="dot {dot}"></span>{esc(name)}</span>'
        f'<span class="iprog">{esc(prog)}</span><span class="inum">요금제 단위 확인 {esc(cnt)}</span>'
        f'<span class="idesc">{esc(d)}</span><span class="igo">자세히 보기 →</span></a>'
        for key, name, dot, prog, cnt, d, href in cards_data) + '</div>'
    table = ('<div class="tablewrap"><table class="dtable"><thead><tr><th>구분</th><th>SKT·SKB</th><th>LG U+</th><th>KT</th></tr></thead><tbody>'
             '<tr><th>상품명</th><td>알뜰한 결합</td><td>참 쉬운 가족 결합</td><td>인터넷–MVNO 이동전화 결합</td></tr>'
             '<tr><th>대상 알뜰폰</th><td>SKT망 9개사</td><td>제휴 34개 법인 후불 요금제</td><td>KT망 제휴 22개사</td></tr>'
             '<tr><th>인터넷 요금 할인(3년)</th><td>100M 4,400 · 500M 11,000 · 1G 13,200원<br>B tv +1,100원</td><td>100/200M 5,500 · 500M 9,900 · 1G 13,200원<br>U+ 휴대폰 결합 시 +440원</td><td>슬림 3,300 · 슬림플러스 9,350<br>베이직·에센스 등 11,000 · 슈퍼프리미엄 16,500원</td></tr>'
             '<tr><th>신청 조건</th><td>1년 이상 신규·재약정 · 동일 개인 명의</td><td>U+ 인터넷 100M 이상 · 본인/가족 알뜰폰</td><td>인터넷 신규 가입 후 익월 말까지 · 1회선</td></tr>'
             '<tr><th>최소 데이터 스펙</th><td>공식 기준 없음</td><td>LTE 11GB+·매일 5GB / 5G 9GB+</td><td>공식 기준 없음(요금제별 확인 필요)</td></tr>'
             '<tr><th>요금제 단위 확인</th><td>' + f'{nS:,}개' + '</td><td>' + f'{nU:,}개' + '</td><td>확인 중(0건)</td></tr>'
             '</tbody></table></div>')
    faq_html = ''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in qa)
    body = f"""<header class="hd">
  <div class="hd-in">
    <a class="logo" href="{prefix}">알뜰픽</a>
    <span class="hd-meta">인터넷 결합 · {nU + nS:,}개 확인</span>
  </div>
</header>

<main class="wrap">
  <nav class="crumb" aria-label="위치"><a href="{prefix}">알뜰픽</a><span class="sep" aria-hidden="true">›</span><span aria-current="page">인터넷 결합</span></nav>
  <div class="phead">
    <span class="kicker">알뜰폰 인터넷 결합 · 집 인터넷별 공식 확인</span>
    <h1>알뜰폰 인터넷 결합 요금제 비교</h1>
    <p class="lead">집 인터넷이 LG U+·SKT·SKB·KT 중 어디든, 그 인터넷과 요금제 단위로 공식 결합이 확인된 알뜰폰 요금제만 모았습니다. 인터넷 요금 할인 금액과 공식 최소 데이터 스펙, 제외 조건을 함께 확인하세요.</p>
    <p class="hmeta">LG U+ {nU:,}개 · SKT·SKB {nS:,}개 확인 · KT 요금제 확인 중 · {COMB_DATE} 기준</p>
    <div class="ctabox"><a href="../#combine" data-ap-clk="combine">알뜰픽 앱 인터넷 결합 탭에서 찾기 →</a></div>
    {_xnav('combine', prefix)}
  </div>

  <section class="summary" aria-label="집 인터넷별 결합 요금제">
    {ispcards}
  </section>

  <section class="rules" aria-label="인터넷 통신사별 결합 조건 비교">
    <div class="box"><h3>SKT·SKB · LG U+ · KT 인터넷 결합 한눈에 비교</h3>
      {table}
      <p class="small">각 통신사 공식 안내(확인일 {COMB_DATE}) 기준. 약정 기간·가입 시점·명의 조건이 다르며, 최종 결합 조건은 가입 전 각 통신사 공식 페이지에서 확인하세요.</p>
    </div>
  </section>

  <section class="faq" aria-label="자주 묻는 질문">
    <h2 class="sec-h2">자주 묻는 질문</h2>
    {faq_html}
  </section>

  <section class="disclaimer">
    <div class="box warn"><h3>결합 가능 여부를 이렇게 구분했습니다</h3>
      <p class="small">‘요금제 단위 확인’은 해당 알뜰폰 요금제 안내에 인터넷 결합 혜택이 표기되고(예: 알닷 알뜰폰+인터넷/IPTV 결합 요금제, SK브로드밴드 인터넷 결합 할인), LG U+는 공식 최소 데이터 스펙까지 충족한 경우만 기본 목록에 담았습니다. 사업자 이름만 공식 제휴사인 요금제는 ‘요금제 단위 확인 필요’로 따로 구분하며, 초저가·특화 요금제를 일괄 ‘결합 가능’으로 표시하지 않습니다.</p>
    </div>
  </section>

  {xcta_block(prefix)}

  <nav class="related" aria-label="검색어별 알뜰폰 최저가">
    <h2 class="sec-h2">검색어별 알뜰폰 최저가</h2>
    {relgrid_html('combine', prefix)}
  </nav>

{FOOTER_HTML.format(datadate=DATADATE, lastmod=LASTMOD, combdate=COMB_DATE, footer_links=footer_links(prefix))}
</main>"""
    kw = '알뜰폰 인터넷 결합, LG U+ 인터넷 결합 알뜰폰, SKT SK브로드밴드 인터넷 결합 알뜰폰, KT 인터넷 결합 알뜰폰, 알뜰한 결합, 참 쉬운 가족 결합, 알뜰폰 결합 요금제, 알뜰픽'
    return html_shell(title, desc, kw, anchor, 'index, follow', ld, prefix, body)

# ---------------- sitemap / index ----------------
def build_sitemap():
    sm = ROOT / 'sitemap.xml'
    old = sm.read_text(encoding='utf-8') if sm.exists() else ''
    locs = re.findall(r'<loc>(.*?)</loc>', old)
    urls = []
    seen = set()
    for loc in locs:
        if loc not in seen:
            urls.append(loc); seen.add(loc)
    for extra in [f'{BASE}combine/', f'{BASE}combine/skb/', f'{BASE}combine/uplus/', f'{BASE}combine/kt/']:
        if extra not in seen:
            urls.append(extra); seen.add(extra)
    # home first, combine right after home
    order = [BASE, f'{BASE}combine/', f'{BASE}combine/uplus/', f'{BASE}combine/skb/', f'{BASE}combine/kt/']
    ordered = [u for u in order if u in seen] + [u for u in urls if u not in order]
    body = []
    for loc in ordered:
        if loc == BASE:
            pr, cf = '1.0', 'daily'
        elif loc.rstrip('/').endswith('/combine'):
            pr, cf = '0.9', 'daily'
        elif '/combine/' in loc:
            pr, cf = '0.8', 'daily'
        else:
            pr, cf = '0.8', 'daily'
        body.append(f'  <url>\n    <loc>{loc}</loc>\n    <lastmod>{GEN_DATE}</lastmod>\n    <changefreq>{cf}</changefreq>\n    <priority>{pr}</priority>\n  </url>\n')
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(body) + '</urlset>\n'
    sm.write_text(xml, encoding='utf-8')
    return len(ordered)

def update_index_nav():
    ip = ROOT / 'index.html'
    s = ip.read_text(encoding='utf-8')
    nav_new = seo_nav_html()
    nav_re = re.compile(r'<nav class="seo-nav".*?</nav>\n?', re.S)
    mm = nav_re.search(s)
    assert mm, 'seo-nav block not found'
    s = s[:mm.start()] + nav_new + s[mm.end():]
    ip.write_text(s, encoding='utf-8')
    return len(s)

FORBIDDEN = ['pyungyo', '평생요금제닷컴', 'CC BY', '.share-btn', 'data-share']

def main():
    global COMB
    build_grids()
    COMB = classify_plans()
    nU = len(COMB['uplus']['strict']); nS = len(COMB['skb']['strict']); nK = len(COMB['kt']['strict'])
    COMBINE_SUBS['combine'] = f'LG U+ {nU:,} · SKB {nS:,} · KT 확인 중'
    COMBINE_SUBS['combine/uplus'] = f'{nU:,}개 · 공식 확인'
    COMBINE_SUBS['combine/skb'] = f'{nS:,}개 · 공식 확인'
    COMBINE_SUBS['combine/kt'] = '요금제 단위 확인 중'
    print('COMBINE strict counts: skb=%d uplus=%d kt=%d' % (nS, nU, nK))
    # landing pages
    for p in ALL_PAGES:
        rows = SUBS[p['slug']][0]
        assert len(rows) > 0, p['slug']
        out = build_landing_page(p)
        fp = ROOT / p['slug'] / 'index.html'
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(out, encoding='utf-8')
        print(f"wrote {p['slug']:14s} {len(rows):5d} plans -> {len(out):7d} chars")
    # combine pages
    for path, html_out in [('combine', build_combine_hub()),
                           ('combine/skb', build_combine_detail('skb')),
                           ('combine/uplus', build_combine_detail('uplus')),
                           ('combine/kt', build_combine_detail('kt'))]:
        fp = ROOT / path / 'index.html'
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(html_out, encoding='utf-8')
        print(f"wrote {path:14s} -> {len(html_out):7d} chars")
    n_urls = build_sitemap()
    print('sitemap urls:', n_urls)
    print('index updated:', update_index_nav())
    # 통신사 45곳 개별 SEO 페이지·가이드 5종·sitemap 보강까지 한 번에 재생성
    import subprocess, sys
    subprocess.run([sys.executable, str(SCRIPTS / 'gen_carrier_guide_seo.py')], check=True)
    # forbidden check
    bad = []
    for fp in list(ROOT.glob('*/index.html')) + [ROOT / 'index.html']:
        t = fp.read_text(encoding='utf-8')
        for k in FORBIDDEN:
            if k in t:
                bad.append((str(fp.relative_to(ROOT)), k))
    assert not bad, bad
    print('forbidden strings: 0')

if __name__ == '__main__':
    main()
