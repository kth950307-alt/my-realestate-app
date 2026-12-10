/* ═══════════════════════════════════════════════════════════════════
   우리부동산 사장님 작업실 — 🔔 새 물건 감시 · 손님 자동 매칭 공통 두뇌
   ───────────────────────────────────────────────────────────────────
   · watch.html  : 관심 동네 · 새 물건/가격 변동 · 📒 장부에 없는 물건 · 지금 전화할 손님
   · call-note.html : 통화 후 손님 조건 한 줄 기록
   · studio.html : 탭 배지(새 물건 N) — 열어 둔 동안 조용히 확인

   쓰는 자료 (모두 이 브라우저에 이미 쌓여 있는 것 그대로)
   · 네이버 매물 추출 저장분  localStorage 'woori.csvorg.rows.v2' (임장 지도·추출기와 같은 칸)
   · 내 장부 매물  웹앱 action=list   (3초 매물 매칭과 같은 주소 'wreal_prop_url')
   · 손님 장부    웹앱 action=customers (손님 리마인드와 같은 주소 'wr_cfg_url')
   · 장부 대조(ledgerBuckets) : 쌓인 추출 자료 전체를 내 장부와 맞춰 '내 장부에 없음'만 따로 뽑는다
     — [✅ 확인했습니다] 기준선과 무관하게 항상 같은 결과. 판정은 지번 또는 평수·층·가격으로만.

   ※ 이 파일은 화면이 아니라 계산만 합니다. 저장은 브라우저(localStorage)에만.
   ═══════════════════════════════════════════════════════════════════ */
(function(){
  'use strict';

  /* ───────── 저장칸 ───────── */
  var LS = {
    dongs : 'woori.watch.dongs.v1',      /* 관심 동네 */
    base  : 'woori.watch.base.v1',       /* 마지막으로 '확인'한 물건 상태 */
    cfgPropUrl : 'wreal_prop_url',       /* 3초 매물 매칭과 같은 칸 */
    cfgPropPw  : 'wreal_prop_pw',
    cfgCustUrl : 'wr_cfg_url',           /* 손님 리마인드와 같은 칸 */
    cfgCustPw  : 'wr_cfg_pw',
    custCache  : 'woori.studio.due.v1',  /* 작업실이 받아 두는 손님 명단 */
    propsCache : 'woori.watch.props.v1', /* 장부 매물 받아 둔 것 */
    csvRows    : 'woori.csvorg.rows.v2', /* 네이버 추출·임장 지도 저장분 */
    recentCall : 'woori.callnote.recent.v1'
  };

  /* ───────── 동네 (네이버 부동산 공장·창고 52곳) ───────── */
  var DONG_GROUPS = [
    { g:'🏭 서해구', dongs:['석남동','가좌동','원창동','경서동','청라동','오류동','왕길동','금곡동','백석동','검암동','마전동','당하동','원당동','불로동'] },
    { g:'🏭 미추홀구', dongs:['도화동','주안동','숭의동'] },
    { g:'🚢 동구·중구', dongs:['송현동','송림동','만석동','화수동','창영동','신흥동','항동','북성동'] },
    { g:'🏭 남동공단', dongs:['논현동','고잔동','남촌동','간석동','도림동','수산동'] },
    { g:'🏭 부평구', dongs:['청천동','갈산동','부개동','산곡동','삼산동','일신동'] },
    { g:'🏭 계양구', dongs:['서운동','작전동','효성동','계산동'] },
    { g:'🏭 부천', dongs:['오정동','삼정동','내동','도당동','고강동','원종동'] },
    { g:'🏭 김포', dongs:['양촌읍','학운리','대곶면','고촌읍','통진읍'] }
  ];
  var DONG_ALL = [];
  DONG_GROUPS.forEach(function(gr){ gr.dongs.forEach(function(d){ DONG_ALL.push(d); }); });
  var MAIN9 = ['석남동','가좌동','원창동','경서동','청라동','도화동','송현동','송림동','주안동'];

  /* ───────── 작은 도우미 ───────── */
  function txt(v){ return (v === null || v === undefined) ? '' : String(v); }
  function trim(v){ return txt(v).replace(/^\s+|\s+$/g, ''); }
  function num(v){ var m = txt(v).replace(/,/g, '').match(/\d+(?:\.\d+)?/); return m ? parseFloat(m[0]) : 0; }
  function round1(n){ return Math.round(n * 10) / 10; }
  function esc(s){
    return txt(s).replace(/[&<>"']/g, function(m){
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m];
    });
  }
  function get(k){ try { return localStorage.getItem(k); } catch(e){ return null; } }
  function set(k, v){ try { localStorage.setItem(k, v); return true; } catch(e){ return false; } }
  function getJSON(k, dflt){
    var raw = get(k);
    if(!raw) return dflt;
    try { var o = JSON.parse(raw); return (o === null || o === undefined) ? dflt : o; } catch(e){ return dflt; }
  }
  function setJSON(k, o){ return set(k, JSON.stringify(o)); }
  function todayStr(){
    var d = new Date();
    return d.getFullYear() + '-' + ('0' + (d.getMonth()+1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2);
  }
  function hhmmNow(){
    var d = new Date();
    return ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2);
  }
  function dayGap(a, b){
    var d1 = new Date(a.getFullYear(), a.getMonth(), a.getDate());
    var d2 = new Date(b.getFullYear(), b.getMonth(), b.getDate());
    return Math.round((d2 - d1) / 86400000);
  }
  function parseDate(s){
    var m = txt(s).match(/(\d{4})\D+(\d{1,2})\D+(\d{1,2})/);
    return m ? new Date(+m[1], +m[2]-1, +m[3]) : null;
  }

  /* ───────── 금액: '1,200/60' · '매매 48억' · '보 3천 월 280' → 만원 숫자 ───────── */
  function wonToMan(v){
    var s = txt(v).replace(/원/g, '').replace(/\s/g, '');
    if(!s) return 0;
    var eok = s.match(/([\d.,]+)억/), man = s.match(/([\d.,]+)만/);
    if(eok || man){
      var total = 0;
      if(eok) total += parseFloat(eok[1].replace(/,/g, '')) * 10000;
      if(man) total += parseFloat(man[1].replace(/,/g, ''));
      if(eok && !man){
        var rest = s.split('억')[1] || '';
        var m2 = rest.match(/([\d.,]+)/);
        var rv = (m2 && rest.indexOf('억') < 0) ? parseFloat(m2[1].replace(/,/g, '')) : 0;
        if(rv && rv < 10000) total += rv;
      }
      return isFinite(total) ? Math.round(total) : 0;
    }
    var n = s.match(/([\d.,]+)/);
    if(!n) return 0;
    var val = parseFloat(n[1].replace(/,/g, ''));
    if(!isFinite(val)) return 0;
    /* '3천' = 3,000만 */
    if(/^[\d.]+천$/.test(s)) val *= 1000;
    return Math.round(val);
  }
  /* 가격 글자 → {dep, rent, sale} (만원) */
  function priceParse(text, tradeHint){
    var raw = trim(text).replace(/\([^)]*\)/g, ' ');
    var kind = tradeKind(raw + ' ' + txt(tradeHint));
    var o = { dep: 0, rent: 0, sale: 0, kind: kind };
    if(!raw) return o;
    if(kind === '매매'){
      var saleSrc = raw.replace(/^(매매가|매매|가격|금액)\s*:?\s*/, '').split(/[\/·]/)[0].split(/[~\-–]/)[0];
      o.sale = wonToMan(saleSrc);
      o.dep = o.sale;
      return o;
    }
    var m1 = raw.match(/보증금\s*([^\/]+?)\s*\/\s*(?:월세|월|월임대)\s*([^\/]+)/);
    if(m1){ o.dep = wonToMan(m1[1]); o.rent = wonToMan(m1[2]); return o; }
    var m2 = raw.replace(/^(월세|임대|전세|단기임대)\s*/, '').match(/^([\d.,억만천]+)\s*\/\s*([\d.,억만천]+)/);
    if(m2){ o.dep = wonToMan(m2[1]); o.rent = wonToMan(m2[2]); return o; }
    o.dep = wonToMan(raw.replace(/^(보증금|월세|전세|임대)\s*:?\s*/, ''));
    return o;
  }
  function tradeKind(s){
    var t = txt(s);
    if(/매매/.test(t)) return '매매';
    if(/전세/.test(t)) return '전세';
    if(/월세|단기/.test(t)) return '월세';
    if(/임대/.test(t)) return '임대';
    return '';
  }
  function dealFamily(kind){
    var k = txt(kind);
    if(/매매/.test(k)) return '매매';
    if(/임대|월세|전세/.test(k)) return '임대';
    return '';
  }
  /* 만원 숫자 → '3,000만' · '48억' */
  function moneyText(v, won){
    var n = Number(v);
    if(!isFinite(n) || n <= 0) return '';
    if(n >= 10000){
      var e = Math.floor(n / 10000), r = Math.round(n % 10000);
      return e + '억' + (r ? ' ' + r.toLocaleString() : '');
    }
    return n.toLocaleString() + (won ? '만' : '');
  }

  /* ───────── 동네 이름 뽑기 ─────────
     '석남동(서구)' · '부평구 갈산동' · '전체(인천서구)' · '인천 서구' 모두 처리 */
  function dongOf(text){
    var s = txt(text);
    for(var i = 0; i < DONG_ALL.length; i++){
      if(s.indexOf(DONG_ALL[i]) >= 0) return DONG_ALL[i];
    }
    var m = s.match(/([가-힣]{1,5}(?:동|읍|면|리))/);
    return m ? m[1] : '';
  }
  /* 손님이 원하는 동네 — 비었거나 '전체'면 아무 데나 */
  function dongPref(text){
    var s = trim(text);
    var d = dongOf(s);
    var any = !s || /전체|무관|상관/.test(s);
    return { dong: d, any: any || !d };
  }

  /* ───────── 평수 ───────── */
  var AREA_CUE = /(희망|원함|원하|구함|구하|찾|필요|필수|내외|정도|이상|이하|미만|문의|급구)/;
  function areaRange(text){
    var m = txt(text).match(/(\d{1,4}(?:\.\d+)?)\s*(?:~|-|–|—|부터|에서)\s*(\d{1,4}(?:\.\d+)?)\s*평/);
    if(!m) return null;
    var a = parseFloat(m[1]), b = parseFloat(m[2]);
    if(!(a > 0) || !(b >= a) || b > 3000) return null;
    return { a:a, b:b };
  }
  function areaSingle(text){
    var re = /(\d{1,4}(?:\.\d+)?)\s*평([^0-9]{0,10})/g, m;
    while((m = re.exec(txt(text)))){
      var v = parseFloat(m[1]);
      if(!(v > 0) || v > 3000) continue;
      var tail = m[2] || '';
      if(!AREA_CUE.test(tail)) continue;
      var mod = (tail.match(/(내외|정도|이상|이하|미만)/) || [''])[0];
      return { v:v, mod:mod };
    }
    return null;
  }
  var areaCache = {};
  /* 손님이 찾는 평수 — 작업실 '손님 리마인드'와 같은 규칙 */
  function custArea(c){
    if(!c) return { lo:null, hi:null, v:0, label:'', known:false };
    var ck = 'c' + txt(c.row) + '|' + txt(c['최소평수']) + '|' + txt(c['상세메모']).length;
    if(areaCache[ck]) return areaCache[ck];
    var minArea = num(c['최소평수']);
    var head = [txt(c['고객명']), txt(c['면적']), txt(c['평수']), txt(c['조건'])].join('  ');
    var memo = txt(c['상세메모']);
    var info;
    var rg = areaRange(head) || areaRange(memo);
    if(rg){
      var v = minArea > 0 ? Math.min(Math.max(minArea, rg.a), rg.b) : (rg.a + rg.b) / 2;
      info = { lo:rg.a, hi:rg.b, v:v, label:round1(rg.a) + '~' + round1(rg.b) + '평', known:true };
    } else if(minArea > 0){
      var mod = '';
      var mm = txt(head + '  ' + memo).match(/(\d{1,4})\s*평\s*(내외|정도|이상|이하|미만)/);
      if(mm && Math.abs(parseFloat(mm[1]) - minArea) < 0.5) mod = mm[2];
      info = {
        lo: (mod === '이하' || mod === '미만') ? 0 : minArea,
        hi: mod === '이상' ? null : minArea,
        v: minArea, label: moneyText(minArea) + '평' + (mod ? ' ' + mod : ''), known:true
      };
    } else {
      var st = areaSingle(head) || areaSingle(memo);
      info = st
        ? { lo: (st.mod === '이하' || st.mod === '미만') ? 0 : st.v, hi: st.mod === '이상' ? null : st.v,
            v: st.v, label: moneyText(st.v) + '평' + (st.mod ? ' ' + st.mod : ''), known:true }
        : { lo:null, hi:null, v:0, label:'', known:false };
    }
    areaCache[ck] = info;
    return info;
  }
  /* 손님이 찾는 평수와 물건 평수의 차이 (겹치면 0) */
  function areaGap(info, p){
    if(!info || !(info.v > 0) || !(p > 0)) return -1;
    var lo = (info.lo === null || info.lo === undefined) ? info.v : info.lo;
    var hi = (info.hi === null || info.hi === undefined) ? info.v : info.hi;
    if(p < lo) return lo - p;
    if(p > hi) return p - hi;
    return 0;
  }
  function areaText(v){ return v > 0 ? (round1(v) + '평') : '평수 미확인'; }

  /* ───────── 층 ───────── */
  function floorOf(v){
    var s = trim(v);
    if(!s) return { known:false };
    if(/전체|무관|상관/.test(s)) return { known:false };
    if(/단독|건물\s*전체/.test(s)) return { whole:true, known:true, text:'단독' };
    var m = s.match(/(지하|지상|[Bb])?\s*(\d{1,3})\s*층?/);
    if(!m) return { known:false };
    var b = m[1] || '';
    var n = parseInt(m[2], 10);
    if(!(n > 0)) return { known:false };
    var under = /지하|^[Bb]$/.test(b);
    return { known:true, under:under, n:n, text:(under ? '지하 ' : '지상 ') + n + '층' };
  }

  /* ───────── 그 칸 평수 (연면적이 건물 전체인 지산·집합공장 대비)
     설명문에 적힌 '2층 140' · '전용 26' 이 실제 임대/매매하는 칸의 평수다. */
  function unitAreaOf(m2, desc, floorText){
    var d = txt(desc);
    var fm = txt(floorText).match(/(\d{1,2})\s*층/);
    var want = fm ? fm[1] : '';
    var best = 0, m;
    var re = /(\d{1,2})\s*층\s*(\d{1,4}(?:\.\d+)?)\s*(㎡|m2|평|p)?/g;
    while((m = re.exec(d))){
      var v = parseFloat(m[2]), unit = m[3] || '';
      if(unit === '㎡' || unit === 'm2') v = v / 3.3058;
      if(!(v >= 3 && v <= 3000)) continue;
      if(want && m[1] === want) return round1(v);
      if(!best) best = v;
    }
    if(best) return round1(best);
    var u = d.match(/전용\s*(\d{1,4}(?:\.\d+)?)\s*(㎡|m2)?/);
    if(u){
      var uv = parseFloat(u[1]);
      if(u[2]) uv = uv / 3.3058;
      if(uv >= 3 && uv <= 3000) return round1(uv);
    }
    return round1((num(m2) || 0) / 3.3058);
  }

  /* ───────── 물건 → 표준 모양 ───────── */
  /* 장부 매물 (웹앱 action=list / properties) */
  function normLedgerProp(p){
    var trade = dealFamily(p['거래구분'] + ' ' + p['가격설명']) || '임대';
    var dep = num(p['보증금_매매가']), rent = num(p['월세']);
    return {
      key: 'L-' + (trim(p['매물번호']) || ('R' + txt(p.row))),
      src: 'ledger',
      id: trim(p['매물번호']),
      trade: trade,
      tradeText: trim(p['거래구분']) || (trade === '매매' ? '공장매매' : '공장임대'),
      dong: dongOf(p['권역']) || trim(p['권역']),
      area: num(p['전용평수']),
      office: num(p['사무실평수']),
      floor: trim(p['해당층수']),
      dep: dep,
      rent: rent,
      sale: trade === '매매' ? dep : 0,
      priceText: trim(p['가격설명']) || priceLabel(dep, rent, trade),
      title: trim(p['매물제목']) || (trim(p['권역']) + ' ' + (num(p['전용평수']) ? round1(num(p['전용평수'])) + '평' : '')),
      memo: trim(p['핵심특징']).replace(/\s+/g, ' ').slice(0, 120),
      jibun: trim(p['상세지번']),
      url: '',
      open: /공개/.test(trim(p['홈페이지노출'])),
      at: trim(p['등록일자']),
      row: p.row
    };
  }
  function priceLabel(dep, rent, trade){
    if(trade === '매매') return '매매 ' + (moneyText(dep) || '-');
    return '보증 ' + (moneyText(dep) || '-') + ' / 월 ' + (moneyText(rent) || '-');
  }
  /* 네이버 추출 저장분 (임장 지도 rows) */
  function normCsvRow(r){
    if(!r) return null;
    var trade = tradeKind(r.trade) || tradeKind(r.price);
    var tFamily = dealFamily(trade) || '임대';
    var pp = priceParse(r.price, r.trade);
    var dep = num(r.fixDep) || pp.dep;
    var rent = num(r.fixRent) || pp.rent;
    var area = unitAreaOf(num(r.floorArea) || num(r.land), r.desc, r.floor);
    var key = trim(r.key);
    var id = trim(r.id);
    if(!key){
      key = id ? ('N-' + id) : ('X-' + [r.dong, r.name, r.price, r.floorArea, r.floor].join('|'));
    }
    if(!/^[NX]/.test(key)) key = 'N-' + key;
    var where = (trim(r.jibun) || trim(r.road) || trim(r.addr) || [trim(r.dong), trim(r.name)].filter(Boolean).join(' ')).replace(/^(인천광역시|인천)\s+/, '');
    /* 지번은 숫자가 있어야 진짜 지번 — '석남동 공장' 같은 글자는 지번이 아니다 */
    var rawJib = trim(r.jibun);
    var realJib = /\d/.test(rawJib.replace(/\s+/g, '')) ? rawJib : '';
    var title = [realJib || trim(r.dong), trim(r.name), area ? (round1(area) + '평') : ''].filter(Boolean).join(' ');
    return {
      key: 'N-' + (id || key.replace(/^N-/, '')),
      src: 'extract',
      id: id,
      trade: tFamily,
      tradeText: trade || tFamily,
      dong: dongOf(r.dong) || trim(r.dong),
      area: area,
      office: 0,
      floor: trim(r.floor),
      dep: dep,
      rent: rent,
      sale: tFamily === '매매' ? dep : 0,
      priceText: trim(r.price),
      title: title || where || '이름 없는 매물',
      memo: trim(r.desc).replace(/\s+/g, ' ').slice(0, 120),
      jibun: realJib,
      addrText: where,
      url: trim(r.url),
      open: true,
      at: trim(r.date) || '',
      broker: trim(r.broker),
      visit: trim(r.visit),
      hidden: !!r.hidden
    };
  }

  /* ───────── 저장분 읽기 ───────── */
  function extractRows(){
    var o = getJSON(LS.csvRows, null);
    var arr = (o && o.rows) ? o.rows : (Object.prototype.toString.call(o) === '[object Array]' ? o : []);
    var out = [];
    (arr || []).forEach(function(r){
      var n = normCsvRow(r);
      if(n && (n.priceText || n.area || n.title)) out.push(n);
    });
    return out;
  }
  function extractCount(){ return extractRows().length; }

  /* 받은 CSV 글자 → 저장분에 합치기 (임장 지도와 같은 칸) */
  var CSV_HEAD = ['매물번호','거래구분','가격','동','주소','매물명','용도','사용승인(연차)','대지면적(㎡)','연면적(㎡)','층','중개사','구분','확인일','중복등록','소유자','설명','위도','경도','지도링크','매물URL'];
  function csvSplit(s){
    var rows = [], row = [], cur = '', q = false;
    s = txt(s).replace(/^\uFEFF/, '');
    for(var i = 0; i < s.length; i++){
      var ch = s.charAt(i);
      if(q){
        if(ch === '"'){ if(s.charAt(i+1) === '"'){ cur += '"'; i++; } else { q = false; } }
        else cur += ch;
      } else if(ch === '"') q = true;
      else if(ch === ','){ row.push(cur); cur = ''; }
      else if(ch === '\n'){ row.push(cur); rows.push(row); row = []; cur = ''; }
      else if(ch !== '\r') cur += ch;
    }
    if(cur !== '' || row.length){ row.push(cur); rows.push(row); }
    return rows;
  }
  function mergeCsv(text){
    var t = trim(text);
    if(!t) return { ok:false, msg:'붙여넣은 내용이 없습니다.' };
    var table = csvSplit(t).filter(function(r){ return r.length > 3; });
    if(table.length < 2) return { ok:false, msg:'CSV 표를 읽지 못했습니다. 네이버 추출기에서 받은 파일인지 확인해 주세요.' };
    var head = table.shift().map(function(h){ return trim(h).replace(/^\uFEFF/, ''); });
    var ix = {};
    head.forEach(function(h, i){ ix[h] = i; });
    if(ix['매물번호'] === undefined && ix['가격'] === undefined){
      return { ok:false, msg:'표의 첫 줄이 매물번호·가격 칸이 아닙니다. 네이버 추출 CSV 파일을 그대로 올려 주세요.' };
    }
    var cur = getJSON(LS.csvRows, null);
    if(!cur || !cur.rows) cur = { rows: [], ownerAll: '', autoMerged: false };
    var have = {};
    (cur.rows || []).forEach(function(r){ if(r && r.key) have[r.key] = 1; if(r && r.id) have['N-' + r.id] = 1; });
    var added = 0;
    table.forEach(function(cells){
      function cell(name){ var i = ix[name]; return (i === undefined) ? '' : trim(cells[i]); }
      var id = cell('매물번호');
      if(!id) return;
      if(have['N-' + id]) return;
      var row = {
        key: 'N-' + id, id: id,
        trade: cell('거래구분'), price: cell('가격'), dong: cell('동'), addr: cell('주소'),
        name: cell('매물명') || cell('용도'), use: cell('용도'), built: cell('사용승인(연차)'),
        land: cell('대지면적(㎡)'), floorArea: cell('연면적(㎡)'), floor: cell('층'),
        broker: cell('중개사'), kind: cell('용도'), date: cell('확인일'), dup: cell('중복등록'),
        naverOwner: cell('소유자'), desc: cell('설명'),
        lat: cell('위도'), lng: cell('경도'), mapUrl: cell('지도링크'), url: cell('매물URL'),
        jibun: '', road: '', bname: '', orig: [], mergedFrom: 0,
        ownerName: '', ownerPhone: '', fixDep: '', fixRent: '', visit: '', memo: '', geo: '',
        ownerRow: false, hidden: false, addedAt: Date.now()
      };
      cur.rows.push(row);
      have['N-' + id] = 1;
      added++;
    });
    if(!added) return { ok:true, added:0, total:cur.rows.length, msg:'이미 저장된 매물뿐입니다.' };
    if(!setJSON(LS.csvRows, cur)) return { ok:false, msg:'브라우저 저장 공간이 부족합니다.' };
    return { ok:true, added:added, total:cur.rows.length, msg:added.toLocaleString() + '건을 임장 지도에 더했습니다.' };
  }

  /* ───────── 웹앱 연결 ───────── */
  function cfg(){
    return {
      custUrl: trim(get(LS.cfgCustUrl)), custPw: get(LS.cfgCustPw) || '',
      propUrl: trim(get(LS.cfgPropUrl)), propPw: get(LS.cfgPropPw) || ''
    };
  }
  function saveCfg(o){
    if(o && o.custUrl !== undefined){
      if(o.custUrl) set(LS.cfgCustUrl, trim(o.custUrl)); else try{ localStorage.removeItem(LS.cfgCustUrl); }catch(e){}
      if(o.custPw) set(LS.cfgCustPw, o.custPw);
    }
    if(o && o.propUrl !== undefined){
      if(o.propUrl) set(LS.cfgPropUrl, trim(o.propUrl)); else try{ localStorage.removeItem(LS.cfgPropUrl); }catch(e){}
      if(o.propPw) set(LS.cfgPropPw, o.propPw);
    }
    return cfg();
  }
  function qs(o){
    var out = [];
    for(var k in o){
      if(o[k] === undefined || o[k] === null || o[k] === '') continue;
      out.push(encodeURIComponent(k) + '=' + encodeURIComponent(o[k]));
    }
    return out.join('&');
  }
  function apiGet(baseUrl, params){
    var url = baseUrl + (baseUrl.indexOf('?') >= 0 ? '&' : '?') + qs(params);
    return fetch(url, { method:'GET', cache:'no-store', redirect:'follow' }).then(function(res){
      return res.text().then(function(text){
        var data = null;
        try { data = JSON.parse(text); } catch(e){}
        if(!data) throw new Error('웹 앱 응답을 읽지 못했습니다 — 주소와 배포 상태(액세스 권한 모든 사용자)를 확인해 주세요.');
        if(!data.ok) throw new Error(data.error || '요청을 처리하지 못했습니다.');
        return data;
      });
    });
  }
  /* 저장(POST text/plain → 막히면 GET) */
  function apiWrite(baseUrl, params){
    return fetch(baseUrl, {
      method:'POST',
      headers:{ 'Content-Type':'text/plain;charset=utf-8' },
      body: JSON.stringify(params),
      redirect:'follow'
    }).then(function(res){
      return res.text().then(function(text){
        var data = null;
        try { data = JSON.parse(text); } catch(e){}
        if(data && data.ok) return data;
        if(data && data.error) throw new Error(data.error);
        return apiGet(baseUrl, params);
      });
    }).catch(function(e){
      if(e && e.message && !/Failed to fetch|NetworkError|Load failed/.test(e.message)) throw e;
      return apiGet(baseUrl, params);
    });
  }

  /* 장부 매물 — 3초 매칭 주소가 있으면 490건 전체, 없으면 손님 웹앱의 공개 매물 */
  function fetchProps(force){
    var c = cfg();
    var cache = getJSON(LS.propsCache, null);
    var fresh = cache && cache.at && (Date.now() - cache.at < (force ? 0 : 30 * 60 * 1000));
    if(fresh && cache.list && cache.list.length) return Promise.resolve(cache.list.slice());
    var usePropUrl = c.propUrl && c.propPw;
    var useCustUrl = c.custUrl && c.custPw;
    if(!usePropUrl && !useCustUrl) return Promise.resolve([]);
    var p = usePropUrl
      ? apiGet(c.propUrl, { pw:c.propPw, action:'list' })
      : apiGet(c.custUrl, { pw:c.custPw, action:'properties' });
    return p.then(function(d){
      var raw = d.properties || [];
      var list = raw.map(normLedgerProp).filter(function(x){ return x.id || x.title; });
      setJSON(LS.propsCache, { at: Date.now(), list: list, from: usePropUrl ? 'ledger' : 'public' });
      return list;
    }).catch(function(e){
      if(cache && cache.list) return cache.list.slice();
      throw e;
    });
  }
  function propsCacheInfo(){
    var c = getJSON(LS.propsCache, null);
    return (c && c.at) ? { at:c.at, n:(c.list || []).length, from:c.from || '' } : null;
  }

  /* 손님 — 작업실이 받아 둔 명단을 먼저 쓰고, 없으면 웹앱에서 */
  function cachedCustomers(){
    var d = getJSON(LS.custCache, null);
    if(d && d.list && d.list.length) return d.list;
    return null;
  }
  function fetchCustomers(force){
    var c = cfg();
    if(!c.custUrl || !c.custPw) return Promise.resolve(cachedCustomers() || []);
    var hit = cachedCustomers();
    if(hit && !force) return Promise.resolve(hit);
    return apiGet(c.custUrl, { pw:c.custPw, action:'customers' }).then(function(d){
      var list = (d.customers || []).slice();
      setJSON(LS.custCache, { list:list, n:list.length, at:hhmmNow(), ts:Date.now() });
      return list;
    }).catch(function(e){
      if(hit) return hit;
      throw e;
    });
  }

  /* ───────── 관심 동네 ───────── */
  function interestDongs(){
    var d = getJSON(LS.dongs, null);
    if(d && d.list && d.list.length) return d.list.slice();
    return MAIN9.slice();
  }
  function setInterestDongs(list){
    var clean = [];
    (list || []).forEach(function(d){ d = trim(d); if(d && clean.indexOf(d) < 0) clean.push(d); });
    setJSON(LS.dongs, { list: clean, at: Date.now() });
    return clean;
  }
  function inInterest(item){
    var list = interestDongs();
    if(!item) return false;
    var d = item.dong;
    if(!d) return false;
    /* '인천 서구'·'기타/인천전역' 처럼 동을 모르는 물건은 내 배후지 전체로 본다 */
    if(/인천|서구|기타|전체|전역/.test(d)){
      for(var j = 0; j < list.length; j++){
        if(DONG_ALL.indexOf(list[j]) >= 0) return true;
      }
    }
    for(var i = 0; i < list.length; i++) if(d === list[i]) return true;
    return false;
  }

  /* ───────── 상태(기준) 와 비교 ───────── */
  function snapOf(items){
    var o = {};
    (items || []).forEach(function(it){
      if(!it || !it.key) return;
      o[it.key] = {
        dep: it.dep || 0, rent: it.rent || 0, sale: it.sale || 0,
        dong: it.dong, area: it.area, floor: it.floor,
        priceText: it.priceText, title: it.title, at: it.at || '', src: it.src
      };
    });
    return o;
  }
  function baseInfo(){ return getJSON(LS.base, null); }
  function baseCount(){ var b = baseInfo(); return b && b.items ? Object.keys(b.items).length : 0; }
  function commitBase(items){
    var snap = snapOf(items);
    var ok = setJSON(LS.base, { at: Date.now(), day: todayStr(), items: snap });
    return ok ? Object.keys(snap).length : -1;
  }
  function resetBase(){ try { localStorage.removeItem(LS.base); } catch(e){} }

  /* 같은 물건인가 — 확실할 때만 합칩니다.
     · 지번을 양쪽 다 알면 지번이 같을 때만
     · 지번을 모르면 (동네·평수·층·값·거래가 모두 같을 때)만
     너무 넓게 합치면 새 물건을 놓히므로 보수적으로 봅니다. */
  function sameProperty(a, b){
    if(!a || !b) return false;
    var ja = trim(a.jibun).replace(/\s+/g, ''), jb = trim(b.jibun).replace(/\s+/g, '');
    if(!/\d/.test(ja)) ja = '';
    if(!/\d/.test(jb)) jb = '';
    if(ja && jb) return ja === jb;
    if(ja || jb) return false;
    if(!a.dong || !b.dong || a.dong !== b.dong) return false;
    if(!(a.area > 0) || !(b.area > 0)) return false;
    if(Math.abs(a.area - b.area) > Math.max(1, a.area * 0.02)) return false;
    var fa = floorOf(a.floor), fb = floorOf(b.floor);
    if(fa.known && fb.known && !fa.whole && !fb.whole && (fa.n !== fb.n || !!fa.under !== !!fb.under)) return false;
    if(a.trade !== b.trade) return false;
    if(a.trade === '매매') return a.sale > 0 && a.sale === b.sale;
    return a.dep > 0 && a.dep === b.dep && a.rent === b.rent;
  }
  /* 지금 물건들 (장부 + 추출 저장분)
     · 같은 물건이 양쪽에 있으면 장부(내 물건)를 남기고 dups 로 몇 곳인지 센다 */
  function allItems(props, rows){
    var list = [];
    var seen = {};
    var byDong = {};
    (props || []).forEach(function(p){
      var n = p.key ? p : normLedgerProp(p);
      if(n.hidden) return;
      if(seen[n.key]) return;
      seen[n.key] = 1;
      if(n.id) seen['N-' + n.id] = 1;
      list.push(n);
      (byDong[n.dong || ''] = byDong[n.dong || ''] || []).push(n);
    });
    (rows || []).forEach(function(r){
      var n = r.key ? r : normCsvRow(r);
      if(!n || n.hidden) return;
      if(seen[n.key]) return;
      if(n.id && seen['N-' + n.id]) return;
      /* 이미 있는 물건(장부·다른 중개사 중복)이면 새로 넣지 않고 숫자만 올린다 */
      var cand = byDong[n.dong || ''] || [];
      for(var i = 0; i < cand.length; i++){
        if(sameProperty(n, cand[i])){
          cand[i].dups = (cand[i].dups || 1) + 1;
          if(n.url && !cand[i].url) cand[i].url = n.url;
          return;
        }
      }
      list.push(n);
      (byDong[n.dong || ''] = byDong[n.dong || ''] || []).push(n);
    });
    return list;
  }
  /* 비교: 새 물건 · 가격 변동 */
  function diff(props, rows){
    var items = allItems(props, rows);
    var base = baseInfo();
    var res = { first:false, fresh:[], up:[], down:[], gone:[], same:0, total:items.length, baseCount:0, at:null };
    if(!base || !base.items || !Object.keys(base.items).length){
      res.first = true;
      return res;
    }
    res.baseCount = Object.keys(base.items).length;
    res.at = base.at || null;
    var now = {};
    items.forEach(function(it){
      if(!it.key) return;
      now[it.key] = 1;
      var b = base.items[it.key];
      if(!b){ res.fresh.push(it); return; }
      var changed = priceChanged(b, it);
      if(changed){
        it.prev = { dep:b.dep, rent:b.rent, sale:b.sale, priceText:b.priceText };
        it.change = changed;
        if(changed.dir === 'down') res.down.push(it); else res.up.push(it);
        return;
      }
      res.same++;
    });
    Object.keys(base.items).forEach(function(k){
      if(now[k]) return;
      var b = base.items[k];
      res.gone.push({ key:k, dong:b.dong, area:b.area, floor:b.floor, title:b.title, priceText:b.priceText, src:b.src });
    });
    return res;
  }
  function priceChanged(b, it){
    if(it.sale > 0 || b.sale > 0){
      var os = b.sale || 0, ns = it.sale || it.dep || 0;
      if(os > 0 && ns > 0 && Math.abs(ns - os) >= 1){
        return { field:'매매가', from:os, to:ns, dir:(ns > os ? 'up' : 'down'), delta:ns - os };
      }
      return null;
    }
    var out = null;
    if(b.dep > 0 && it.dep > 0 && Math.abs(it.dep - b.dep) >= 1){
      out = { field:'보증금', from:b.dep, to:it.dep, dir:(it.dep > b.dep ? 'up' : 'down'), delta:it.dep - b.dep };
    }
    if(b.rent > 0 && it.rent > 0 && Math.abs(it.rent - b.rent) >= 1){
      var r = { field:'월세', from:b.rent, to:it.rent, dir:(it.rent > b.rent ? 'up' : 'down'), delta:it.rent - b.rent };
      if(!out) out = r;
      else { out.extra = r; out.dir = (out.dir === 'down' || r.dir === 'down') ? 'down' : 'up'; }
    }
    return out;
  }

  /* ═════════ 내 장부에 있는 물건인가 (장부 대조) ═════════
     A 확실히 내 장부에 있음 : 지번 일치, 또는 (평수 ±3%·층 일치·가격 일치)
     B 비슷한 내 물건 있음   : 평수·층은 맞는데 가격이 다르거나 그 반대
     C 내 장부에 없음        : 어디에도 안 걸림 */
  function jibunClean(v){
    var s = trim(v).replace(/\s+/g, '');
    return /\d/.test(s) ? s : '';
  }
  function floorCompat(a, b){
    var fa = floorOf(a), fb = floorOf(b);
    if(fa.whole || fb.whole) return true;
    if(!fa.known || !fb.known) return true;
    return fa.n === fb.n && !!fa.under === !!fb.under;
  }
  function ledgerHit(p, it){
    if(!p || !it) return '';
    if(p.src !== 'ledger' || p.hidden) return '';
    if(p.trade !== it.trade) return '';
    var ja = jibunClean(p.jibun), jb = jibunClean(it.jibun);
    if(ja && jb && ja === jb) return 'A';
    if(!floorCompat(p.floor, it.floor)) return '';
    var samePrice = p.trade === '매매'
      ? (p.sale > 0 && it.sale > 0 && p.sale === it.sale)
      : (p.dep > 0 && it.dep > 0 && p.dep === it.dep && p.rent === it.rent);
    var gap = (p.area > 0 && it.area > 0) ? Math.abs(p.area - it.area) : -1;
    if(samePrice && (gap < 0 || gap <= Math.max(2, p.area * 0.03))) return 'A';
    if(gap >= 0 && gap <= Math.max(3, p.area * 0.05)) return 'B';
    if(samePrice) return 'B';
    return '';
  }
  /* 중복(다른 중개사 같은 물건) 합치기 — 장부 대조용이라 평수 5%까지 본다 */
  function dupSame(a, b){
    if(!a || !b) return false;
    if(a.dong !== b.dong || a.trade !== b.trade) return false;
    if(!floorCompat(a.floor, b.floor)) return false;
    if(a.trade === '매매'){
      if(!(a.sale > 0) || a.sale !== b.sale) return false;
    } else if(a.dep !== b.dep || a.rent !== b.rent || !(a.dep > 0)) return false;
    if(a.area > 0 && b.area > 0){
      if(Math.abs(a.area - b.area) > Math.max(1, a.area * 0.05)) return false;
    }
    return true;
  }
  /* 지금 쌓인 추출 자료 전체를 내 장부와 맞춰 본다 (감시 기준과 무관) */
  function ledgerBuckets(props, rows){
    var out = { have:[], near:[], miss:[], total:0, ledCount:0, byDong:{} };
    var led = [], ledByDong = {};
    (props || []).forEach(function(p){
      var n = p && p.key ? p : normLedgerProp(p || {});
      if(!n || n.src !== 'ledger' || n.hidden) return;
      led.push(n);
      (ledByDong[n.dong || ''] = ledByDong[n.dong || ''] || []).push(n);
    });
    out.ledCount = led.length;
    var uniq = [], seenKey = {}, byDongRow = {};
    (rows || []).forEach(function(r){
      var n = r && r.key ? r : normCsvRow(r);
      if(!n || n.hidden || n.src !== 'extract') return;
      if(seenKey[n.key]) return;
      seenKey[n.key] = 1;
      var bucket = byDongRow[n.dong || ''] || (byDongRow[n.dong || ''] = []);
      for(var i = 0; i < bucket.length; i++){
        if(dupSame(n, bucket[i])){ bucket[i].dups = (bucket[i].dups || 1) + 1; return; }
      }
      bucket.push(n);
      uniq.push(n);
    });
    out.total = uniq.length;
    uniq.forEach(function(it){
      var grade = '', near = null, cand = ledByDong[it.dong || ''] || [];
      for(var i = 0; i < cand.length; i++){
        var m = ledgerHit(cand[i], it);
        if(m === 'A'){ grade = 'A'; near = cand[i]; break; }
        if(m === 'B'){ grade = 'B'; near = cand[i]; }
      }
      it.grade = grade || 'C';
      it.near = near;
      if(it.grade === 'A') out.have.push(it);
      else if(it.grade === 'B') out.near.push(it);
      else {
        out.miss.push(it);
        var k = it.dong || '동네 미상';
        out.byDong[k] = (out.byDong[k] || 0) + 1;
      }
    });
    return out;
  }

  /* ───────── 손님 ↔ 물건 맞춰 보기 ───────── */
  function activeCustomer(c){
    var st = txt(c && c['진행상태']);
    if(/계약완료/.test(st)) return false;
    if(/보류/.test(st)) return false;
    if(/계약됨/.test(txt(c && c['상세메모']))) return false;
    return true;
  }
  /* 맞으면 점수·배지, 안 맞으면 null */
  function matchCustomer(c, p){
    if(!c || !p) return null;
    var badges = [], warn = [], score = 0;

    /* 거래 종류 — 손님은 임대인데 물건이 매매면 전화할 이유가 없다 */
    var cFamily = dealFamily(txt(c['희망거래']));
    if(cFamily && p.trade && cFamily !== p.trade) return null;
    if(cFamily) badges.push(cFamily === '매매' ? '매매' : '임대');

    /* 동네 */
    var dp = dongPref(c['선호권역']);
    if(dp.any){
      badges.push('동네 무관');
    } else if(dp.dong && p.dong){
      if(dp.dong !== p.dong) return null;
      badges.push(p.dong + ' 일치');
      score += 3;
    } else if(dp.dong && !p.dong){
      /* 물건 동네를 모르면 동네로 거르지 않는다 */
    }

    /* 평수 ±20평 — 손님이 찾는 평수를 알 때만 */
    var ai = custArea(c);
    var gap = areaGap(ai, p.area);
    if(gap < 0){
      badges.push('평수 미확인');
    } else if(gap > 20){
      return null;
    } else if(gap === 0){
      badges.push('평수 딱 맞음');
      score += 4;
    } else {
      badges.push('평수 ' + Math.round(gap * 10) / 10 + '평 차');
      score += 3;
    }

    /* 층 */
    var cf = floorOf(c['희망층수']);
    var pf = floorOf(p.floor);
    if(cf.known && !cf.whole){
      if(pf.known){
        if(pf.whole || (pf.n === cf.n && !!pf.under === !!cf.under)){
          badges.push('층 일치');
          score += 2;
        } else {
          warn.push('층 다름(손님 ' + cf.text + ' · 물건 ' + (pf.text || p.floor) + ')');
        }
      }
    } else if(cf.whole){
      badges.push('층 무관');
    }

    /* 예산 */
    if(p.trade === '매매'){
      var budSale = num(c['최대예산_보증금']);
      if(budSale > 0 && p.sale > 0){
        if(p.sale <= budSale){ badges.push('예산 안'); score += 2; }
        else warn.push('예산 초과(물건 ' + moneyText(p.sale) + ' > 손님 ' + moneyText(budSale) + ')');
      }
    } else {
      var budDep = num(c['최대예산_보증금']), budRent = num(c['최대월세']);
      var okBudget = 0, useBudget = 0;
      if(budDep > 0 && p.dep > 0){ useBudget++; if(p.dep <= budDep) okBudget++; else warn.push('보증 초과(' + moneyText(p.dep) + ' > ' + moneyText(budDep) + ')'); }
      if(budRent > 0 && p.rent > 0){ useBudget++; if(p.rent <= budRent) okBudget++; else warn.push('월세 초과(' + moneyText(p.rent) + ' > ' + moneyText(budRent) + ')'); }
      if(useBudget && okBudget === useBudget){ badges.push('예산 안'); score += 2; }
    }
    return { score:score, badges:badges, warn:warn, gap:gap };
  }
  function matchForProp(prop, customers){
    var out = [];
    (customers || []).forEach(function(c){
      if(!activeCustomer(c)) return;
      var m = matchCustomer(c, prop);
      if(!m) return;
      out.push({ c:c, m:m });
    });
    out.sort(function(a, b){
      if(a.m.warn.length !== b.m.warn.length) return a.m.warn.length - b.m.warn.length;
      if(b.m.score !== a.m.score) return b.m.score - a.m.score;
      var ga = a.m.gap < 0 ? 999 : a.m.gap, gb = b.m.gap < 0 ? 999 : b.m.gap;
      return ga - gb;
    });
    return out;
  }
  /* 손님 한 명에게 맞는 물건 (통화 기록 화면에서 사용) */
  function matchForCustomer(cust, props, limit){
    var out = [];
    (props || []).forEach(function(p){
      var m = matchCustomer(cust, p);
      if(!m) return;
      out.push({ p:p, m:m });
    });
    out.sort(function(a, b){
      if(a.m.warn.length !== b.m.warn.length) return a.m.warn.length - b.m.warn.length;
      if(b.m.score !== a.m.score) return b.m.score - a.m.score;
      var ga = a.m.gap < 0 ? 999 : a.m.gap, gb = b.m.gap < 0 ? 999 : b.m.gap;
      return ga - gb;
    });
    return limit ? out.slice(0, limit) : out;
  }
  function custName(c){
    var n = trim(c && c['고객명']);
    return n || '이름 없음';
  }
  function custPhone(c){
    return txt(c && c['연락처']).replace(/[^0-9+]/g, '');
  }
  function custLine(c){
    var bits = [];
    var dp = dongPref(c['선호권역']);
    if(!dp.any && dp.dong) bits.push(dp.dong);
    else bits.push('전체');
    var ai = custArea(c);
    if(ai.known) bits.push(ai.label);
    var cd = floorOf(c['희망층수']);
    if(cd.known && !cd.whole) bits.push(cd.text);
    var dep = num(c['최대예산_보증금']), rent = num(c['최대월세']);
    if(dep > 0 || rent > 0){
      bits.push(dealFamily(c['희망거래']) === '매매'
        ? (moneyText(dep) || '?') + '까지'
        : '보 ' + (moneyText(dep) || '-') + ' / 월 ' + (moneyText(rent) || '-'));
    }
    return bits.join(' · ');
  }
  function propLine(p){
    if(!p) return '';
    var bits = [p.dong || '동네?', areaText(p.area)];
    var f = floorOf(p.floor);
    if(f.known) bits.push(f.whole ? '단독' : f.text);
    bits.push(p.priceText || priceLabel(p.dep, p.rent, p.trade));
    return bits.join(' · ');
  }

  /* ═════════ 통화 후 한 줄 → 손님 조건 ═════════
     예) '김사장 010-1234-5678 가좌동 80평 1층 보3000 월280'
         '구내식당 010-8880-7440 원창동 40평 내외 1층 보증 5000 월 300 급함'
         '261210 석남동 50평 문의 010-1234-5678 매매 8억' */
  function parseCallNote(text){
    var raw = trim(text);
    var out = {
      raw: raw, name:'', phone:'', deal:'', dong:'', floor:'', areaMin:'', areaText:'',
      dep:'', rent:'', sale:'', memo:'', remind:'', ok:false
    };
    if(!raw) return out;
    var rest = raw;

    /* 연락처 */
    var ph = rest.match(/(01[016789])[-.\s]?(\d{3,4})[-.\s]?(\d{4})/);
    if(ph){
      out.phone = ph[1] + '-' + ph[2] + '-' + ph[3];
      rest = rest.replace(ph[0], ' ');
    } else {
      var ph2 = rest.match(/\b(010|011|016|017|018|019)\d{7,8}\b/);
      if(ph2){
        var d0 = ph2[0];
        out.phone = d0.slice(0, 3) + '-' + d0.slice(3, d0.length - 4) + '-' + d0.slice(-4);
        rest = rest.replace(ph2[0], ' ');
      }
    }

    /* 거래 종류 + 바로 뒤 금액('매매 8억') */
    var dealM = rest.match(/(매매|전세|월세|임대)/);
    var dealMoney = 0;
    if(dealM){
      out.deal = /매매/.test(dealM[1]) ? '공장매매' : '공장임대';
      rest = rest.replace(dealM[1], ' ');
      if(/매매|전세/.test(dealM[1])){
        var dm2 = rest.match(/([\d.,]+)\s*(억|만)/);
        if(dm2) dealMoney = wonToMan(dm2[0]);
      }
    }

    /* 동네 */
    var dong = '';
    for(var i = 0; i < DONG_ALL.length; i++){
      if(rest.indexOf(DONG_ALL[i]) >= 0){ dong = DONG_ALL[i]; break; }
    }
    if(!dong){
      var dm = rest.match(/([가-힣]{1,5}(?:동|읍|면|리))/);
      if(dm) dong = dm[1];
    }
    if(dong){
      out.dong = dong;
      rest = rest.replace(dong, ' ');
    }

    /* 평수 */
    var rg = rest.match(/(\d{1,4}(?:\.\d+)?)\s*(?:~|-|–)\s*(\d{1,4}(?:\.\d+)?)\s*평/);
    if(rg){
      out.areaMin = rg[1];
      out.areaText = rg[1] + '~' + rg[2] + '평';
      rest = rest.replace(rg[0], ' ');
    } else {
      var am = rest.match(/(\d{1,4}(?:\.\d+)?)\s*평\s*(내외|정도|이상|이하|미만)?/);
      if(am){
        out.areaMin = am[1];
        out.areaText = am[1] + '평' + (am[2] ? ' ' + am[2] : '');
        rest = rest.replace(am[0], ' ');
      }
    }

    /* 층 — '1층' '지상 2층' '지하1층' 'B1' */
    var fm = rest.match(/(지상|지하|[Bb])?\s*(\d{1,2})\s*층/);
    if(fm){
      var under = /지하|^[Bb]$/.test(fm[1] || '');
      out.floor = (under ? '지하 ' : '지상 ') + parseInt(fm[2], 10) + '층';
      rest = rest.replace(fm[0], ' ');
    }

    /* 돈 — '보 3000 월 280' · '3000/280' · '보증금 3,000 / 월 280' · '매매 8억' */
    var dep = 0, rent = 0;
    var slash = rest.match(/([\d.,억만천]+)\s*\/\s*([\d.,억만천]+)/);
    var pair = rest.match(/보(?:증금?)?\s*[:]?\s*([\d.,억만천]+)\s*(?:\/|,|·|월세?|월)?\s*([\d.,억만천]+)/);
    var depOnly = rest.match(/보(?:증금?)?\s*[:]?\s*([\d.,억만천]+)/);
    var rentOnly = rest.match(/월세?\s*[:]?\s*([\d.,억만천]+)/);
    if(slash){
      dep = wonToMan(slash[1]); rent = wonToMan(slash[2]);
      rest = rest.replace(slash[0], ' ');
    } else if(pair){
      dep = wonToMan(pair[1]); rent = wonToMan(pair[2]);
      rest = rest.replace(pair[0], ' ');
    } else {
      if(depOnly){ dep = wonToMan(depOnly[1]); rest = rest.replace(depOnly[0], ' '); }
      if(rentOnly){ rent = wonToMan(rentOnly[1]); rest = rest.replace(rentOnly[0], ' '); }
    }
    if(out.deal === '공장매매'){
      if(!dep && dealMoney){ dep = dealMoney; rest = rest.replace(/([\d.,]+)\s*(?:억|만)\s*원?/, ' '); }
      rent = 0;
    }
    out.dep = dep ? String(dep) : '';
    out.rent = rent ? String(rent) : '';

    /* 남은 글자 → 이름(앞 낱말) + 메모 — '급함·문의' 같은 말이 나오면 이름은 거기서 끊는다 */
    var STOP = /^(급함|급해요|급구|급매|문의|필수|바로|이번주|내외|정도|가능|협의|니다|함)$/;
    var left = trim(rest.replace(/[,·\/]+/g, ' ').replace(/\s+/g, ' '));
    var toks = left ? left.split(' ') : [];
    var nameToks = [], restToks = [], stopped = false;
    for(var t = 0; t < toks.length; t++){
      var tk = toks[t];
      if(!stopped && STOP.test(tk)){ stopped = true; restToks.push(tk); continue; }
      if(!stopped && /^\d/.test(tk) && !/^\d{6}$/.test(tk)){ restToks.push(tk); continue; }
      if(!stopped && nameToks.length < 3){ nameToks.push(tk); continue; }
      stopped = true;
      restToks.push(tk);
    }
    var name = trim(nameToks.join(' '));
    var memo = trim(restToks.join(' '));
    /* 연락처 앞에서 사람/업체 이름을 잡는 쪽이 더 정확할 때 */
    if(ph){
      var pre = trim(raw.slice(0, raw.indexOf(ph[0])).replace(/[,·\/]+$/, ''));
      pre = pre.replace(/(지상|지하|[Bb])?\s*\d{1,2}\s*층/g, ' ');
      if(dong) pre = trim(pre.replace(dong, ' '));
      pre = trim(pre.replace(/\s+/g, ' '));
      if(pre && pre.length <= 20 && !/\d{2,}/.test(pre) && name.indexOf(pre) < 0){ name = pre; }
    }
    out.name = name.slice(0, 24);
    out.memo = memo.slice(0, 120);
    if(out.memo === out.name) out.memo = '';
    out.ok = !!(out.phone && (out.dong || out.areaMin || dep || out.name));
    return out;
  }

  /* ───────── 알림 ───────── */
  function beep(){
    try {
      var AC = window.AudioContext || window.webkitAudioContext;
      if(!AC) return;
      var ac = new AC();
      var o = ac.createOscillator(), g = ac.createGain();
      o.type = 'sine'; o.frequency.value = 880;
      g.gain.value = 0.001;
      o.connect(g); g.connect(ac.destination);
      o.start();
      g.gain.exponentialRampToValueAtTime(0.18, ac.currentTime + 0.03);
      g.gain.exponentialRampToValueAtTime(0.0001, ac.currentTime + 0.7);
      o.stop(ac.currentTime + 0.75);
      setTimeout(function(){ try { ac.close(); } catch(e){} }, 1200);
    } catch(e){}
  }
  function notify(title, body, tag){
    beep();
    try {
      if('Notification' in window && Notification.permission === 'granted'){
        var n = new Notification(title, { body: body || '', tag: tag || 'woori-watch', renotify: true });
        n.onclick = function(){ try { window.focus(); } catch(e){} n.close(); };
      }
    } catch(e){}
  }
  function askNotify(){
    if(!('Notification' in window)) return Promise.resolve('none');
    if(Notification.permission !== 'default') return Promise.resolve(Notification.permission);
    return Notification.requestPermission();
  }

  /* ───────── 한 번에 확인 (작업실 배지·감시 화면 공용) ───────── */
  function scan(opts){
    opts = opts || {};
    var rows = extractRows();
    return fetchProps(opts.force).then(function(props){
      var d = diff(props, rows);
      d.props = props;
      d.rows = rows;
      d.ledger = ledgerBuckets(props, rows);
      d.interest = interestDongs();
      d.freshInWatch = d.fresh.filter(inInterest).length + (d.up.concat(d.down)).filter(inInterest).length;
      return d;
    }).catch(function(e){
      var d = diff(propsCacheNow(), rows);
      d.props = propsCacheNow();
      d.rows = rows;
      d.ledger = ledgerBuckets(propsCacheNow(), rows);
      d.interest = interestDongs();
      d.freshInWatch = d.fresh.filter(inInterest).length + (d.up.concat(d.down)).filter(inInterest).length;
      d.error = (e && e.message) || '장부를 읽지 못했습니다';
      return d;
    });
  }
  function propsCacheNow(){
    var c = getJSON(LS.propsCache, null);
    return (c && c.list) ? c.list : [];
  }
  /* 작업실 배지용 — 조용히 확인만 (기준은 건드리지 않음) */
  function pendingCount(){
    try {
      var rows = extractRows();
      var d = diff(propsCacheNow(), rows);
      if(d.first) return 0;
      var hit = 0;
      d.fresh.forEach(function(x){ if(inInterest(x)) hit++; });
      d.up.concat(d.down).forEach(function(x){ if(inInterest(x)) hit++; });
      return hit;
    } catch(e){ return 0; }
  }
  /* 작업실에서 주기적으로 — 장부를 새로 받아 두고 배지 숫자만 돌려준다 */
  function refreshQuiet(){
    return fetchProps(false).then(function(){
      return { n: pendingCount(), at: hhmmNow() };
    }).catch(function(){ return { n: pendingCount(), at: hhmmNow() }; });
  }

  window.WATCH = {
    LS: LS,
    DONG_GROUPS: DONG_GROUPS, DONG_ALL: DONG_ALL, MAIN9: MAIN9,
    cfg: cfg, saveCfg: saveCfg, apiGet: apiGet, apiWrite: apiWrite,
    fetchProps: fetchProps, propsCacheInfo: propsCacheInfo, fetchCustomers: fetchCustomers,
    cachedCustomers: cachedCustomers,
    extractRows: extractRows, extractCount: extractCount, mergeCsv: mergeCsv,
    interestDongs: interestDongs, setInterestDongs: setInterestDongs, inInterest: inInterest,
    allItems: allItems, diff: diff, commitBase: commitBase, resetBase: resetBase, baseInfo: baseInfo, baseCount: baseCount,
    ledgerBuckets: ledgerBuckets, ledgerHit: ledgerHit, unitAreaOf: unitAreaOf,
    matchCustomer: matchCustomer, matchForProp: matchForProp, matchForCustomer: matchForCustomer,
    custArea: custArea, custLine: custLine, custName: custName, custPhone: custPhone, propLine: propLine,
    areaText: areaText, moneyText: moneyText, priceLabel: priceLabel, dongOf: dongOf, dongPref: dongPref,
    floorOf: floorOf, wonToMan: wonToMan, priceParse: priceParse,
    parseCallNote: parseCallNote,
    scan: scan, pendingCount: pendingCount, refreshQuiet: refreshQuiet,
    notify: notify, askNotify: askNotify, beep: beep, hhmmNow: hhmmNow, todayStr: todayStr,
    esc: esc, trim: trim, num: num
  };
})();
