#!/usr/bin/env python3
"""naver-extract.html 를 _bmk.js 하나로 다시 만든다.  (v4 · 2026.12.10)

북마크 버튼 코드는 _bmk.js 파일 하나에만 있다.
이 스크립트를 돌리면 HTML 안의 버튼 링크(href)와 '코드 복사하기' 칸이 _bmk.js 내용으로 채워지고,
「휴대폰에서 바로」 카드(링크·글 붙여넣기 → 임장 지도로 보내기)의 동작이 tail 스크립트로 들어간다.
  python3 build-naver-extract.py
"""
import re
import pathlib

repo = pathlib.Path(__file__).resolve().parent
html = (repo / 'naver-extract.html').read_text(encoding='utf-8')
code = (repo / '_bmk.js').read_text(encoding='utf-8').strip()

VER = 'v4'
TAG = '우리부동산 김소장 전용 도구 · v4 (2026.12.10 · 동네 52곳·휴대폰 붙여넣기판)'

# 1) title tag
html = re.sub(r'<div class="tag">.*?</div>',
              '<div class="tag">' + TAG + '</div>',
              html, count=1, flags=re.S)

# 2) the draggable button
html = re.sub(r'    <a class="drop" id="bmk".*?</a>',
              '    <a class="drop" id="bmk" href="#" draggable="true">📌 네이버 매물 추출 ' + VER + '</a>',
              html, count=1, flags=re.S)

# 3) hint + warning under the button
html = re.sub(r'    <p class="drophint">.*?</p>\n(    <div class="warn">.*?</div>\n)?',
              '    <p class="drophint">▲ 이 <b>' + VER + ' 버튼</b>을 마우스로 잡아서, 화면 맨 위 <b>즐겨찾기(북마크) 바</b>에 끌어다 놓으세요</p>\n'
              '    <div class="warn">\n'
              '      <b>예전에 받은 버튼이 이미 있다면</b>, 그 버튼을 <b>오른쪽 클릭 → 삭제</b>로 지운 뒤 이 ' + VER + ' 버튼을 새로 끌어다 놓아 주세요. '\
              '예전 버튼은 동네 이름·좌표를 잘못 읽습니다.\n'
              '    </div>\n',
              html, count=1, flags=re.S)

html = re.sub(r'<p class="note">설치 후 즐겨찾기 바에 .*?</p>',
              '<p class="note">설치 후 즐겨찾기 바에 <b>📌 네이버 매물 추출 ' + VER + '</b> 라는 버튼이 하나 생깁니다. 그게 매일 쓰는 버튼입니다. '
              '<b>휴대폰에서는</b> 아래 <b>② 휴대폰에서 바로</b> 칸에 링크를 붙여넣는 방법이 더 빠릅니다.</p>',
              html, count=1, flags=re.S)

# 4) troubleshooting rows
html = re.sub(r'<tr><th>(예전 버튼이 안 먹어요|예전 버튼|버튼이 안 먹어요)</th><td>.*?</td></tr>',
              '<tr><th>예전 버튼이 안 먹어요</th><td>네이버가 화면을 새로 바꿔서 예전 버튼은 동작하지 않습니다. 즐겨찾기 바의 예전 버튼을 <b>오른쪽 클릭 → 삭제</b>하고, 위 <b>' + VER + ' 초록 버튼</b>을 다시 끌어다 놓으세요.</td></tr>',
              html, count=1, flags=re.S)
if '좌표 없음 · 직접 입력' not in html:
    html = html.replace(
        '<tr><th>“목록을 찾지 못했어요”</th>',
        '<tr><th>“좌표 없음 · 직접 입력” 이라고 나와요</th><td>네이버가 그 매물의 위치정보(위도·경도)를 아예 주지 않는 매물입니다. '
        '전체의 10% 정도가 그렇고, 고장이 아니라 네이버에 그 매물 위치값이 없는 것입니다. 그 줄은 옆의 🏠 버튼으로 네이버 매물을 열어 '
        '<b>지번 칸에 직접</b> 적어 주세요.</td></tr>\n      <tr><th>“목록을 찾지 못했어요”</th>', 1)

# 4-1) 칸 설명·주의 문구
html = html.replace(
    '<tr><th>동 · 매물명 · 용도</th><td>석남동 · 공장 · 공장/창고</td></tr>',
    '<tr><th>동</th><td>법정동 (예: 석남동) — 네이버 주소 칸에서 그대로 읽기 때문에 “렌트프리” 같은 설명 말이 섞이지 않습니다</td></tr>\n'
    '      <tr><th>주소</th><td>동까지 주소 (예: 인천시 서해구 석남동) — 위치정보가 없는 매물도 이 칸으로 찾을 수 있습니다</td></tr>\n'
    '      <tr><th>매물명 · 용도</th><td>공장 · 공장/창고</td></tr>')
html = re.sub(r'<p class="note">같은 매물을 여러 중개사가 올린 경우에는 .*?</p>',
              '<p class="note">같은 자리에서 가격·면적까지 같은 물건을 여러 중개사가 올린 경우에는 <b>한 줄로 합쳐지고</b> 중개사 이름만 이어 붙습니다. '
              '네이버가 위치정보(위도·경도)를 주지 않는 매물은 그 칸을 비우고 <b>주소</b> 칸을 대신 채워 둡니다.</p>',
              html, count=1, flags=re.S)

# 5) '코드 복사하기' 칸은 스크립트가 채운다
html = re.sub(r'(<textarea id="codebox" readonly>).*?(</textarea>)', r'\1\2', html, flags=re.S)

# 6) tail: single source of truth + page behaviour
tail = '''<script type="text/plain" id="bmksrc">
''' + code + '''</script>
<script>
(function(){
  var src = document.getElementById('bmksrc').textContent.trim();
  var code = 'javascript:' + src;
  var box = document.getElementById('codebox');
  box.value = src;
  var a = document.getElementById('bmk');
  a.setAttribute('href', code);
  a.addEventListener('dragstart', function(){ a.style.outline = '0'; });
  a.addEventListener('click', function(e){
    e.preventDefault();
    alert('여기서 그냥 누르면 동작하지 않아요.\\n\\n이 초록 버튼을 마우스로 잡아서 화면 맨 위 즐겨찾기(북마크) 바에 끌어다 놓아 주세요.');
  });

  /* ── 북마크릿 코드 1탭 복사 (PC는 즐겨찾기 수정, 휴대폰은 붙여넣기용) ── */
  Array.prototype.forEach.call(document.querySelectorAll('[data-copybmk]'), function(cbtn){
    cbtn.addEventListener('click', function(){
      box.select();
      var done = function(){
        cbtn.textContent = '복사됐습니다 ✓';
        setTimeout(function(){ cbtn.textContent = cbtn.getAttribute('data-label') || '북마크릿 코드 복사'; }, 2500);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(code).then(done, function(){ try{ document.execCommand('copy'); }catch(e){} done(); });
      } else { try{ document.execCommand('copy'); }catch(e){} done(); }
    });
  });

  /* ── 동네 칩: 누르면 그 동네 공장·창고 지도가 새 탭에 열리고 이름도 복사 ── */
  var MAPBASE = 'https://fin.land.naver.com/map?realEstateTypes=E02&tradeTypes=A1-B1-B2&query=';
  var chipMode = 'open';
  var note = document.getElementById('chipnote');
  function copyName(t){
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t);
      else { var ta = document.createElement('textarea'); ta.value = t; ta.style.cssText='position:fixed;left:-9999px'; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.remove(); }
    } catch(e){}
  }
  var seg = document.getElementById('chipMode');
  if (seg) seg.addEventListener('click', function(e){
    var b = e.target.closest('[data-mode]');
    if (!b) return;
    chipMode = b.getAttribute('data-mode');
    Array.prototype.forEach.call(seg.querySelectorAll('[data-mode]'), function(x){ x.classList.toggle('on', x === b); });
    if (note) note.textContent = chipMode === 'open'
      ? '동네를 누르면 그 동네 공장·창고 지도가 새 탭에 열리고, 이름도 같이 복사됩니다.'
      : '동네를 누르면 이름만 복사됩니다. 네이버 지도 검색창에 붙여넣고 Enter 하세요.';
  });
  var chips = document.getElementById('chips');
  if (chips) chips.addEventListener('click', function(e){
    var b = e.target.closest('.chip');
    if (!b) return;
    var t = b.getAttribute('data-dong');
    copyName(t);
    b.classList.add('on');
    setTimeout(function(){ b.classList.remove('on'); }, 1200);
    if (chipMode === 'open') {
      window.open(MAPBASE + encodeURIComponent(t), '_blank', 'noopener');
      if (note) note.textContent = '“' + t + '” 공장·창고 지도를 열었습니다 · 이름도 복사해 두었습니다(검색창에 붙여넣기).';
    } else {
      if (note) note.textContent = '“' + t + '” 복사됐습니다. 네이버 부동산 검색창에 붙여넣고 Enter 하세요.';
    }
  });

  /* ══════════ ② 휴대폰에서 바로 — 링크·글 붙여넣기 → 임장 지도 ══════════
     네이버 부동산 앱/웹에서 [공유 → 링크 복사]한 주소, 화면 글자, CSV, JSON 무엇이든
     붙여넣으면 매물번호·동·거래·가격·평수·층을 읽어 한 줄로 만든다.
     [📊 임장 지도로 보내기]는 csv-organizer 가 쓰는 저장칸(woori.csvorg.rows.v2)에
     매물을 합쳐 넣고 그 화면을 연다. (같은 브라우저·같은 주소에서만 이어진다) */
  var LS_ROWS = 'woori.csvorg.rows.v2';
  var HEAD = ['매물번호','거래구분','가격','동','주소','매물명','용도','사용승인(연차)','대지면적(㎡)','연면적(㎡)','층','중개사','구분','확인일','중복등록','소유자','설명','위도','경도','지도링크','매물URL'];
  var box = document.getElementById('pasteBox');
  var stat = document.getElementById('pbStat');
  var list = document.getElementById('pbList');
  var parsed = [];

  function trim(v){ return String(v == null ? '' : v).replace(/\\s+$/,'').replace(/^\\s+/,''); }
  function wonMan(s){
    s = String(s || '').replace(/\\s/g, '');
    var m = s.match(/^([\\d,.]+)억(?:([\\d,]+)만?)?/);
    if (m) {
      var eok = parseFloat(m[1].replace(/,/g,'')) || 0;
      var man = m[2] ? parseFloat(m[2].replace(/,/g,'')) : 0;
      return String(Math.round(eok * 10000 + man));
    }
    var m2 = s.match(/^([\\d,]+)만?/);
    return m2 ? String(Math.round(parseFloat(m2[1].replace(/,/g,'')) || 0)) : '';
  }
  function idFromUrl(u){
    if (!u) return '';
    var m = String(u).match(/articles?\\/(\\d{6,})/) || String(u).match(/[?&]articleNo=(\\d{6,})/) || String(u).match(/article\\/info\\/(\\d{6,})/);
    return m ? m[1] : '';
  }
  function areaM2ToPyeong(v){ var n = parseFloat(String(v).replace(/,/g,'')); return isFinite(n) && n > 0 ? String(Math.round(n / 3.305785 * 10) / 10) : ''; }

  /* 글자 한 덩어리 → 매물 한 줄 */
  function parseBlock(text){
    var raw = String(text || '');
    var urls = raw.match(/https?:\\/\\/[^\\s"'<>]+/g) || [];
    var body = raw.replace(/https?:\\/\\/[^\\s"'<>]+/g, ' ').replace(/[ \\t]+/g, ' ');
    var bodyFlat = body.replace(/\\n+/g, ' · ');
    var d = { url: urls[0] || '', id: idFromUrl(urls[0] || '') };

    var tm = bodyFlat.match(/(매매|전세|월세|단기임대)/);
    d.trade = tm ? tm[1] : '';

    /* 가격: "매매 46억", "월세 2,500/250", "보증금 3,000 / 월 250" */
    var pm = bodyFlat.match(/(매매|전세|월세)\\s*([\\d,.]+\\s*억(?:\\s*[\\d,]+\\s*만?)?(?:\\s*[\\d,]+\\s*원)?)/);
    if (pm && pm[2]) d.price = pm[1] + ' ' + trim(pm[2]);
    if (!d.price) {
      var m2 = bodyFlat.match(/([\\d,]{2,})\\s*\\/\\s*([\\d,]{1,})/);
      if (m2) d.price = m2[1] + '/' + m2[2];
    }

    /* 동: "석남동 650-103" 처럼 지번이 붙은 형태를 먼저 */
    var jm = bodyFlat.match(/([가-힣]{1,5}(?:동|리))\\s*(\\d{1,4}(?:-\\d{1,4})?)/);
    if (jm) { d.dong = jm[1]; d.jibun = jm[1] + ' ' + jm[2]; }
    if (!d.dong) { var dm = bodyFlat.match(/([가-힣]{1,5}(?:동|리))/); d.dong = dm ? dm[1] : ''; }

    /* 평수: "439.4평" 또는 "대지 439.4㎡" */
    var py = bodyFlat.match(/([\\d,.]+)\\s*평/);
    if (py) d.areaPyeong = trim(py[1]);
    var lm = bodyFlat.match(/대지\\s*(?:면적)?\\s*([\\d,.]+)\\s*(?:㎡|m2|제곱미터)/);
    if (lm) d.land = trim(lm[1]);
    var fm = bodyFlat.match(/(?:연면적|건물|전용)\\s*([\\d,.]+)\\s*(?:㎡|m2|제곱미터)/);
    if (fm) d.floorArea = trim(fm[1]);

    var fl = bodyFlat.match(/(지상|지하)?\\s*(\\d{1,2})\\s*층/);
    if (fl) d.floor = (fl[1] || '') + fl[2] + '층';

    var br = bodyFlat.match(/([가-힣A-Za-z0-9()\\s]{2,22}(?:공인중개사사무소|부동산|중개법인))/);
    if (br) d.broker = trim(br[1]).slice(0, 30);

    var desc = body.split(/\\n+/).map(trim).filter(function(l){ return l && l.length > 12; })
      .sort(function(a, b){ return b.length - a.length; })[0] || '';
    d.desc = desc.slice(0, 160);

    d.use = /창고/.test(bodyFlat) ? (d.trade === '매매' ? '창고' : '창고') : (/공장/.test(bodyFlat) ? '공장' : '');
    d.kind = d.use;
    d.name = [d.dong, d.use].filter(Boolean).join(' ');
    if (!d.dong && !d.id) return null;
    return d;
  }

  function csvSplit(s){
    var rows = [], row = [], cur = '', q = false;
    s = String(s).replace(/^\\uFEFF/, '');
    for (var i = 0; i < s.length; i++) {
      var ch = s[i];
      if (q) {
        if (ch === '"') { if (s[i+1] === '"') { cur += '"'; i++; } else { q = false; } }
        else cur += ch;
      } else if (ch === '"') q = true;
      else if (ch === ',') { row.push(cur); cur = ''; }
      else if (ch === '\\n') { row.push(cur); rows.push(row); row = []; cur = ''; }
      else if (ch !== '\\r') cur += ch;
    }
    if (cur !== '' || row.length) { row.push(cur); rows.push(row); }
    return rows;
  }

  function parseAll(){
    var txt = box ? box.value : '';
    var out = [];
    if (!trim(txt)) { parsed = []; paint(); return []; }

    /* ① 북마크릿 JSON 결과를 붙여넣은 경우 */
    var t = trim(txt);
    if (t.charAt(0) === '{' && t.indexOf('"rows"') >= 0) {
      try {
        var o = JSON.parse(t);
        (o.rows || []).forEach(function(r){ out.push(fromObj(r)); });
        parsed = out; paint(); return out;
      } catch(e){}
    }
    /* ② CSV(추출 파일 내용)를 붙여넣은 경우 */
    if (t.indexOf('매물번호,거래구분') >= 0) {
      var rows = csvSplit(t).filter(function(r){ return r.length > 3; });
      var head = rows.shift() || [];
      var ix = {};
      HEAD.forEach(function(h, i){ ix[h] = i; });
      rows.forEach(function(r){
        out.push(fromObj({
          id: r[ix['매물번호']] || '', trade: r[ix['거래구분']], price: r[ix['가격']],
          dong: r[ix['동']], addr: r[ix['주소']], name: r[ix['매물명']], use: r[ix['용도']],
          built: r[ix['사용승인(연차)']], land: r[ix['대지면적(㎡)']], floorArea: r[ix['연면적(㎡)']],
          floor: r[ix['층']], broker: r[ix['중개사']], kind: r[ix['구분']], date: r[ix['확인일']],
          dup: r[ix['중복등록']], naverOwner: r[ix['소유자']], desc: r[ix['설명']],
          lat: r[ix['위도']], lng: r[ix['경도']], mapUrl: r[ix['지도링크']], url: r[ix['매물URL']]
        }));
      });
      parsed = out; paint(); return out;
    }
    /* ③ 그 밖: 줄/빈 줄 단위로 잘라 한 덩어리씩 */
    txt.split(/\\n{2,}/).map(trim).filter(Boolean).forEach(function(block){
      if (block.indexOf('http') < 0 && block.split(/\\n/).length === 1 && block.length < 6) return;
      var row = parseBlock(block);
      if (row) out.push(fromObj(row));
    });
    parsed = out; paint(); return out;
  }

  function fromObj(r){
    var id = trim(r.id || '');
    var dong = trim(r.dong || '');
    var trade = trim(r.trade || '');
    var price = trim(r.price || '');
    var land = trim(r.land || '');
    var floorArea = trim(r.floorArea || '');
    var py = trim(r.areaPyeong || '');
    if (!py && land) py = areaM2ToPyeong(land);
    if (!py && floorArea) py = areaM2ToPyeong(floorArea);
    return {
      id: id, trade: trade, price: price, dong: dong, addr: trim(r.addr || ''),
      name: trim(r.name || ''), use: trim(r.use || r.kind || ''), built: trim(r.built || ''),
      land: land, floorArea: floorArea, floor: trim(r.floor || ''), broker: trim(r.broker || ''),
      kind: trim(r.kind || ''), date: trim(r.date || ''), dup: trim(r.dup || ''),
      naverOwner: trim(r.naverOwner || ''), desc: trim(r.desc || ''),
      lat: trim(r.lat || ''), lng: trim(r.lng || ''), mapUrl: trim(r.mapUrl || ''), url: trim(r.url || ''),
      jibun: trim(r.jibun || ''), py: py
    };
  }

  function rowLabel(d){
    var bits = [d.dong || '동 미확인'];
    if (d.trade) bits.push(d.trade);
    if (d.price) bits.push(d.price);
    if (d.py) bits.push(d.py + '평');
    if (!d.id) bits.push('번호 없음');
    return bits.join(' · ');
  }
  function paint(){
    if (!stat) return;
    if (!parsed.length) {
      stat.textContent = box && trim(box.value) ? '읽지 못했습니다 — 네이버 매물 링크(주소)를 한 줄씩 넣어 보세요.' : '붙여넣으면 여기에 몇 건인지 보입니다.';
      stat.className = 'pbstat' + (box && trim(box.value) ? ' warn' : '');
      if (list) list.innerHTML = '';
      return;
    }
    var noId = parsed.filter(function(d){ return !d.id; }).length;
    stat.className = 'pbstat ok';
    stat.textContent = '✅ ' + parsed.length + '건을 읽었습니다' + (noId ? (' · 그중 ' + noId + '건은 매물번호가 없어 지도에서 지번을 채워야 합니다') : '');
    if (!list) return;
    list.innerHTML = parsed.slice(0, 30).map(function(d, i){
      return '<div class="pbrow"><b>' + (i + 1) + '</b><span>' + esc(rowLabel(d)) + '</span>' +
        (d.url ? '<a href="' + esc(d.url) + '" target="_blank" rel="noopener">원문</a>' : '') + '</div>';
    }).join('') + (parsed.length > 30 ? '<div class="pbmore">앞의 30건만 보여 줍니다 (전부 보냅니다)</div>' : '');
  }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(m){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]; }); }

  /* csv-organizer 저장칸에 합치기 */
  function toOrgRow(d){
    var key = d.id || ('X-' + [d.dong, d.name, d.price, d.land, d.floorArea, d.floor].join('|'));
    return {
      key: key, id: d.id, trade: d.trade, price: d.price, dong: d.dong, addr: d.addr,
      name: d.name, use: d.use, built: d.built, land: d.land, floorArea: d.floorArea,
      floor: d.floor, broker: d.broker, kind: d.kind || d.use, date: d.date || '', dup: d.dup,
      naverOwner: d.naverOwner, desc: d.desc, lat: d.lat, lng: d.lng, mapUrl: d.mapUrl, url: d.url,
      jibun: d.jibun, road: '', bname: '', orig: [], mergedFrom: 0,
      ownerName: '', ownerPhone: '', fixDep: '', fixRent: '', visit: '', memo: '', geo: '',
      ownerRow: false, hidden: false, addedAt: Date.now()
    };
  }
  function storeRows(){
    var cur = null;
    try { cur = JSON.parse(localStorage.getItem(LS_ROWS) || 'null'); } catch(e){}
    if (!cur || !cur.rows) cur = { rows: [], ownerAll: '', autoMerged: false };
    var have = {};
    cur.rows.forEach(function(r){ if (r && r.key) have[r.key] = 1; });
    var added = 0, dup = 0;
    parsed.forEach(function(d){
      var row = toOrgRow(d);
      if (have[row.key]) { dup++; return; }
      have[row.key] = 1;
      cur.rows.push(row);
      added++;
    });
    try { localStorage.setItem(LS_ROWS, JSON.stringify(cur)); }
    catch(e){ return { ok: false, msg: '브라우저 저장 공간이 부족합니다 — CSV로 받아서 올려 주세요' }; }
    return { ok: true, added: added, dup: dup, total: cur.rows.length };
  }

  function csvText(){
    function cell(v){ v = v == null ? '' : String(v); return /[",\\n\\r]/.test(v) ? '"' + v.split('"').join('""') + '"' : v; }
    var lines = [HEAD.join(',')];
    parsed.forEach(function(d){
      lines.push([d.id, d.trade, d.price, d.dong, d.addr, d.name, d.use, d.built, d.land, d.floorArea,
        d.floor, d.broker, d.kind, d.date, d.dup, d.naverOwner, d.desc, d.lat, d.lng, d.mapUrl, d.url].map(cell).join(','));
    });
    return lines.join('\\r\\n');
  }

  function flash(btn, msg){
    if (!btn) return;
    var old = btn.textContent;
    btn.textContent = msg;
    setTimeout(function(){ btn.textContent = old; }, 2200);
  }

    var bSend = document.getElementById('btnSend');
  var bCsv = document.getElementById('btnCsv2');
  var bClr = document.getElementById('btnPasteClear');
  if (box) box.addEventListener('input', function(){ clearTimeout(box.__t); box.__t = setTimeout(parseAll, 250); });
  if (bSend) bSend.addEventListener('click', function(){
    parseAll();
    if (!parsed.length) { if (stat) { stat.textContent = '먼저 링크나 글자를 붙여넣어 주세요.'; stat.className = 'pbstat warn'; } return; }
    var r = storeRows();
    if (!r.ok) { if (stat) { stat.textContent = r.msg; stat.className = 'pbstat warn'; } return; }
    if (stat) {
      stat.className = 'pbstat ok';
      stat.textContent = '✅ 임장 지도로 보냈습니다 — 새로 ' + r.added + '건' + (r.dup ? (' · 이미 있던 ' + r.dup + '건') : '') +
        ' · 지도에 모두 ' + r.total + '건. 잠시 뒤 지도 화면이 열립니다.';
    }
    var inStudio = false;
    try { inStudio = !!(window.parent && window.parent !== window); } catch(e){}
    setTimeout(function(){
      if (inStudio) {
        try { window.parent.postMessage({ type:'studio:goto', key:'csv' }, location.origin || '*'); return; } catch(e){}
      }
      location.href = 'csv-organizer.html';
    }, 700);
  });
  if (bCsv) bCsv.addEventListener('click', function(){
    parseAll();
    if (!parsed.length) { if (stat) { stat.textContent = '먼저 링크나 글자를 붙여넣어 주세요.'; stat.className = 'pbstat warn'; } return; }
    var blob = new Blob(['\\ufeff' + csvText()], { type: 'text/csv;charset=utf-8;' });
    var a2 = document.createElement('a');
    a2.href = URL.createObjectURL(blob);
    a2.download = 'naver_paste_' + new Date().toISOString().slice(0, 10).replace(/-/g, '') + '.csv';
    document.body.appendChild(a2); a2.click(); a2.remove();
    flash(bCsv, '📥 내려받았습니다');
  });
  if (bClr) bClr.addEventListener('click', function(){
    if (box) box.value = '';
    parsed = []; paint();
    if (stat) { stat.textContent = '지웠습니다.'; stat.className = 'pbstat'; }
    if (list) list.innerHTML = '';
  });

  paint();
})();
</script>
</body>
</html>
'''

cut = html.find('<script type="text/plain" id="bmksrc">')
if cut < 0:
    cut = html.rindex('<script>')
html = html[:cut] + tail

(repo / 'naver-extract.html').write_text(html, encoding='utf-8')
print('built: html', len(html), 'chars / code', len(code), 'chars')
