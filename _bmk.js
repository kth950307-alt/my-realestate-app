(function () {
  'use strict';
  if (window.__nbgRun) { return; }
  window.__nbgRun = 1;
  function bar() { return document.getElementById('__nbg_bar'); }
  function say(t) { var b = bar(); if (b) { b.textContent = t; } }
  function finish(msg, hold) { window.__nbgRun = 0; say(msg); setTimeout(function () { var b = bar(); if (b) { b.remove(); } }, hold || 9000); }
  if (!/(^|\.)land\.naver\.com$/.test(location.hostname || '')) {
    window.__nbgRun = 0;
    alert('\uB124\uC774\uBC84 \uBD80\uB3D9\uC0B0 \uD654\uBA74\uC5D0\uC11C \uB20C\uB7EC \uC8FC\uC138\uC694.');
    return;
  }
  var old = bar(); if (old) { old.remove(); }
  var el = document.createElement('div');
  el.id = '__nbg_bar';
  el.style.cssText = 'position:fixed;top:14px;left:0;right:0;margin:0 auto;width:max-content;max-width:92vw;z-index:2147483647;background:#0b7a43;color:#fff;font:600 15px sans-serif;padding:12px 20px;border-radius:12px;box-shadow:0 8px 24px rgba(0,0,0,0.32);text-align:center';
  el.textContent = '\uB124\uC774\uBC84 \uBD80\uB3D9\uC0B0 \uB9E4\uBB3C\uC744 \uBAA8\uC73C\uB294 \uC911...';
  document.body.appendChild(el);
  function tx(e) { return e ? String(e.textContent || '').replace(/\s+/g, ' ').trim() : ''; }

  /* Match elements whose class token ends with __field (old site) or _hash_field (new site).
     e.g. item_title__name (old) / _4rknnG_name (new) */
  function hasFld(e, s) {
    var cl = (e.getAttribute && e.getAttribute('class')) || '';
    if (!cl) { return false; }
    var parts = String(cl).split(/\s+/);
    for (var i = 0; i < parts.length; i++) {
      var t = parts[i];
      if (!t) { continue; }
      if (t === '__' + s) { return true; }
      if (t.length > s.length + 1 && t.charAt(t.length - s.length - 1) === '_' && t.slice(-s.length) === s) { return true; }
    }
    return false;
  }
  function flds(root, s) {
    var all = root.querySelectorAll('[class]'), out = [];
    for (var i = 0; i < all.length; i++) { if (hasFld(all[i], s)) { out.push(all[i]); } }
    return out;
  }
  function fld(root, s) { var a = flds(root, s); return a.length ? a[0] : null; }

  function cardsFin() { return [].slice.call(document.querySelectorAll('li[data-sentry-component="ArticleCard"]')); }
  function cardsNew() { return [].slice.call(document.querySelectorAll('.item_list .item, .item_list--article .item')).filter(function (x) { return !!x.querySelector('.item_inner'); }); }
  function cards() { var f = cardsFin(); return f.length ? f : cardsNew(); }

  function scrollerOf() {
    var c = cards()[0];
    if (!c) { return document.querySelector('.e1v7Mq_scroller'); }
    var p = c.parentElement;
    while (p && p !== document.body) {
      var oy = getComputedStyle(p).overflowY;
      if ((oy === 'auto' || oy === 'scroll') && p.scrollHeight > p.clientHeight + 10) { return p; }
      p = p.parentElement;
    }
    return document.querySelector('.e1v7Mq_scroller');
  }

  function articleId(li) {
    var a = li.querySelector('a[href*="/articles/"]');
    if (a) {
      var m = String(a.getAttribute('href')).match(/articles\/(\d+)/);
      if (m) { return m[1]; }
    }
    var ns = [].slice.call(li.querySelectorAll('[data-nlog-params]')), id = '';
    ns.forEach(function (n) {
      if (id) { return; }
      try { var o = JSON.parse(n.getAttribute('data-nlog-params')); if (o && o.content_id) { id = String(o.content_id); } } catch (e) {}
    });
    return id;
  }

  /* ── 신버전(fin.land.naver.com) 카드의 속살 읽기 ── */
  function fiberOf(el) {
    var ks = Object.keys(el), i;
    for (i = 0; i < ks.length; i++) { if (ks[i].indexOf('__reactFiber$') === 0) { return el[ks[i]]; } }
    for (i = 0; i < ks.length; i++) { if (ks[i].indexOf('__reactInternalInstance$') === 0) { return el[ks[i]]; } }
    return null;
  }

  /* 카드 위쪽 컴포넌트들이 들고 있는 매물 정보를 전부 모은다
     (대표 매물 · 같은 자리 중복등록 목록 · 화면 목록 원본) */
  function finParts(li) {
    var f = fiberOf(li), rep = null, dup = null, list = null;
    for (var i = 0; i < 14 && f; i++) {
      var p = f.memoizedProps;
      if (p && typeof p === 'object') {
        if (!rep && p.representativeArticleInfo && p.representativeArticleInfo.articleNumber) { rep = p.representativeArticleInfo; }
        if (!rep && p.articleInfo && p.articleInfo.articleNumber) { rep = p.articleInfo; }
        if (!dup && p.duplicatedArticleInfo) { dup = p.duplicatedArticleInfo; }
        if (!list && Object.prototype.toString.call(p.list) === '[object Array]') { list = p.list; }
      }
      f = f.return;
    }
    return { rep: rep, dup: dup, list: list };
  }

  /* 네이버가 준 주소 안의 좌표만 꺼낸다 (없으면 null) */
  function coordOf(a) {
    if (!a || !a.address || !a.address.coordinates) { return null; }
    var c = a.address.coordinates;
    var y = (c.yCoordinate != null) ? c.yCoordinate : c.latitude;
    var x = (c.xCoordinate != null) ? c.xCoordinate : c.longitude;
    if (y == null || x == null) { return null; }
    if (!isFinite(Number(y)) || !isFinite(Number(x))) { return null; }
    if (!Number(y) || !Number(x)) { return null; }
    return { lat: String(y), lng: String(x) };
  }

  /* 좌표 찾기: 대표 매물 → 같은 자리 중복등록 → 화면 목록 원본 순서로 확인 */
  function finCoord(parts, id) {
    var c = coordOf(parts.rep), i, j;
    if (c) { return c; }
    if (parts.dup && parts.dup.articleInfoList) {
      for (i = 0; i < parts.dup.articleInfoList.length; i++) { c = coordOf(parts.dup.articleInfoList[i]); if (c) { return c; } }
    }
    if (parts.list && id) {
      for (i = 0; i < parts.list.length; i++) {
        var e = parts.list[i];
        if (!e) { continue; }
        var cand = [];
        if (e.representativeArticleInfo) { cand.push(e.representativeArticleInfo); }
        if (e.articleNumber) { cand.push(e); }
        if (e.duplicatedArticleInfo && e.duplicatedArticleInfo.articleInfoList) { cand = cand.concat(e.duplicatedArticleInfo.articleInfoList); }
        for (j = 0; j < cand.length; j++) {
          if (String(cand[j].articleNumber) === String(id)) { c = coordOf(cand[j]); if (c) { return c; } }
        }
      }
    }
    return null;
  }

  /* 동 이름인지 확인 — '냉장,냉동' · '602,렌트프리' · '근거리' 같은 설명 말은 걸러낸다 */
  function isDongName(s) {
    s = String(s || '').trim();
    if (!s || s.length > 10) { return false; }
    if (/[,\d]/.test(s)) { return false; }
    if (!/^[가-힣]+$/.test(s)) { return false; }
    return /[동읍면가리]$/.test(s);
  }

  function getFiberCell(el) {
    var rk = Object.keys(el).find(function (k) { return k.indexOf('__react') === 0; });
    if (!rk) { return null; }
    var f = el[rk];
    for (var i = 0; i < 15 && f; i++) {
      var p = f.memoizedProps;
      if (p && typeof p === 'object') {
        var ks = Object.keys(p);
        for (var j = 0; j < ks.length; j++) {
          var v = p[ks[j]];
          if (v && typeof v === 'object' && (v.articleNo || v.latitude)) { return v; }
        }
      }
      f = f.return;
    }
    return null;
  }

  /* new site card: fin.land.naver.com */
  function parseFin(li) {
    var name = tx(fld(li, 'name'));
    if (!name) { return null; }
    var price = tx(fld(li, 'price'));
    var sums = flds(li, 'item-summary').map(tx);
    var badges = flds(li, 'item-badge');
    var owner = '', kind = '', day = '';
    badges.forEach(function (b) {
      var t = tx(b), cls = String(b.getAttribute('class') || '');
      if (/type-owner/.test(cls) || /^\uC18C\uC720\uC790/.test(t)) { owner = '\uC18C\uC720\uC790'; }
      var m = t.match(/^(\uD655\uC778\uB9E4\uBB3C|\uB4F1\uB85D)\s*([\d.]+)/);
      if (m) { kind = m[1]; day = m[2].replace(/\./g, '-'); }
    });
    var bs = flds(li, 'item-source').concat(flds(li, 'button-link')).map(tx).filter(function (v, i, arr) { return v && arr.indexOf(v) === i; });
    var gm = tx(fld(li, 'text-more')).match(/\uC911\uAC1C\uC0AC\s*(\d+)\s*\uACF3/);
    var parts = finParts(li);
    var art = parts.rep || null;
    var addr = (art && art.address) ? art.address : null;
    var city = addr && addr.city ? String(addr.city).trim() : '';
    var div = addr && addr.division ? String(addr.division).trim() : '';
    var dong = (addr && addr.sector) ? String(addr.sector).trim() : '';
    if (!isDongName(dong)) { dong = ''; }
    var sub = name;
    if (dong && name.indexOf(dong) === 0) { sub = name.slice(dong.length).trim(); }
    if (!dong) {
      var dm = name.match(/^([\uAC00-\uD7A3]{2,6}(?:\uB3D9|\uC74D|\uBA74|\uAC00))\s+(.+)$/);
      if (dm) { dong = dm[1]; sub = dm[2]; }
    }
    if (!sub) { sub = name; }
    var addrText = [city, div, dong].filter(Boolean).join(' ');
    var area = sums[2] || '', land = '', floorArea = '';
    var am = area.match(/\uB300\uC9C0\s*([\d.,]+)\s*\u33A1/);
    if (am) { land = am[1]; }
    var fm = area.match(/\uC5F0\uBA74\uC801\s*([\d.,]+)/);
    if (fm) { floorArea = fm[1]; }
    var tm = price.match(/^(\uB9E4\uB9E4|\uC804\uC138|\uC6D4\uC138|\uB2E8\uAE30)/);
    var id = articleId(li) || ((art && art.articleNumber) ? String(art.articleNumber) : '');
    var co = finCoord(parts, id);
    var lat = co ? co.lat : '';
    var lng = co ? co.lng : '';
    var label = addrText || ((dong ? dong + ' ' : '') + (sub || ''));
    var mapUrl = (lat && lng) ? ('https://map.kakao.com/link/map/' + encodeURIComponent(label || '\uACF5\uC7A5') + ',' + lat + ',' + lng) : '';
    return { id: id, url: id ? 'https://fin.land.naver.com/articles/' + id : '', mapUrl: mapUrl, lat: lat, lng: lng, trade: tm ? tm[1] : '', price: price, dong: dong, addr: addrText, sub: sub, use: sums[0] || '', built: sums[1] || '', land: land, floorArea: floorArea, floor: sums[3] || '', brokers: bs.join(' / '), owner: owner, kind: kind, day: day, dup: gm ? gm[1] : '', desc: tx(fld(li, 'text-comment')) };
  }

  /* old site card: new.land.naver.com */
  function parseNew(el) {
    var c = getFiberCell(el);
    var sub = (c && (c.buildingName || c.articleName)) || tx(el.querySelector('.item_title .text')) || tx(el.querySelector('.item_title'));
    var trade = (c && c.tradeTypeName) || tx(el.querySelector('.price_line .type'));
    var pval = (c && c.dealOrWarrantPrc) || tx(el.querySelector('.price_line .price'));
    var price = (trade && pval) ? (trade + ' ' + pval) : (trade || pval);
    if (!price && !sub) { return null; }
    var id = c && c.articleNo ? String(c.articleNo) : '';
    var lat = c && c.latitude ? String(c.latitude) : '';
    var lng = c && c.longitude ? String(c.longitude) : '';
    var mapUrl = (lat && lng) ? ('https://map.kakao.com/link/map/' + encodeURIComponent(sub || '\uACF5\uC7A5') + ',' + lat + ',' + lng) : '';
    var artUrl = id ? ('https://new.land.naver.com/offices?articleNo=' + id) : '';
    var lines = [].slice.call(el.querySelectorAll('.info_area .line'));
    var use = (c && c.realEstateTypeName) || (lines[0] ? tx(lines[0].querySelector('.type')) : '');
    var spec0 = lines[0] ? tx(lines[0].querySelector('.spec')) : '';
    var desc = (c && c.articleFeatureDesc) || (lines[1] ? tx(lines[1].querySelector('.spec')) : '');
    var land = c && c.area1 ? String(c.area1) : '';
    var floorArea = c && c.area2 ? String(c.area2) : '';
    var floor = c && c.floorInfo ? String(c.floorInfo) + '\uCE35' : '';
    if (spec0 && (!land || !floor)) {
      var sp = spec0.split(',');
      var areaPart = (sp[0] || '').trim();
      if (!floor) { floor = (sp[1] || '').trim(); }
      if (!land && !floorArea) {
        var mm = areaPart.match(/([\d.,]+)\s*\/\s*([\d.,]+)/);
        if (mm) { land = mm[1]; floorArea = mm[2]; }
        else { var sm = areaPart.match(/([\d.,]+)/); if (sm) { floorArea = sm[1]; } }
      }
    }
    var tags = (c && c.tagList) ? c.tagList : [].slice.call(el.querySelectorAll('.tag_area .tag')).map(tx);
    var built = '';
    tags.forEach(function (t) { if (!built && /\uB144/.test(t)) { built = t; } });
    var owner = (el.querySelector('.type-owner') || (c && c.tradeCheckedByOwner)) ? '\uC18C\uC720\uC790' : '';
    var kind = '', day = '';
    var cf = tx(el.querySelector('.label_area .type-confirmed')) || tx(el.querySelector('.label_area .icon-badge'));
    if (cf) {
      var cm = cf.match(/^(\uD655\uC778\uB9E4\uBB3C|\uB4F1\uB85D)\s*([\d.]+)/);
      if (cm) { kind = cm[1]; day = cm[2].replace(/\.$/, '').replace(/\./g, '-'); }
    }
    if (!day && c && c.articleConfirmYmd) {
      var ymd = String(c.articleConfirmYmd);
      if (ymd.length === 8) { kind = kind || '\uD655\uC778\uB9E4\uBB3C'; day = ymd.slice(2, 4) + '-' + ymd.slice(4, 6) + '-' + ymd.slice(6, 8); }
    }
    var bs = [];
    if (c && c.realtorName) { bs.push(c.realtorName); }
    if (c && c.cpName && bs.indexOf(c.cpName) < 0) { bs.push(c.cpName); }
    if (!bs.length) { bs = [].slice.call(el.querySelectorAll('.cp_area .agent_name')).map(tx).filter(function (v, i, arr) { return v && arr.indexOf(v) === i; }); }
    var dup = (c && c.sameAddrCnt && c.sameAddrCnt > 1) ? String(c.sameAddrCnt) : '';
    if (!dup) { var gm = tx(el).match(/\uC911\uAC1C\uC0AC\s*(\d+)\s*\uACF3/); if (gm) { dup = gm[1]; } }
    var dong = '';
    var dm = desc.match(/([\uAC00-\uD7A3]{2,6}(?:\uB3D9|\uC74D|\uBA74|\uAC00))(?:[\s,]|$)/);
    if (dm && isDongName(dm[1])) { dong = dm[1]; }
    return { id: id, url: artUrl, mapUrl: mapUrl, lat: lat, lng: lng, trade: trade, price: price, dong: dong, addr: '', sub: sub, use: use, built: built, land: land, floorArea: floorArea, floor: floor, brokers: bs.join(' / '), owner: owner, kind: kind, day: day, dup: dup, desc: desc };
  }

  function parse(li) { return li.tagName === 'LI' ? parseFin(li) : parseNew(li); }

  var seen = {}, order = [], seenDup = {}, dupMerged = 0, mergedIds = {};

  /* 같은 자리 · 같은 물건인지 판단하는 열쇄 (중개사만 다르게 여러 번 올린 매물)
     사이트마다 표기만 다른 값(층 '1F'·'지상1층'·'1/-층', 면적 '198.3'·'198.30', 가격 '1,800만/180만'·'1,800/180')을
     같은 값으로 맞춰 비교한다. */
  function numOf(v) {
    var s = String(v == null ? '' : v).replace(/,/g, '').trim();
    if (!s) { return ''; }
    var n = Number(s.replace(/[^\d.]/g, ''));
    return (isFinite(n) && n) ? String(n) : '';
  }
  function areaKeyOf(v) {          /* ㎡ — 1㎡ 단위로 반올림해 소수점 표기 차이를 흡수 */
    var n = numOf(v);
    return n ? String(Math.round(Number(n))) : '';
  }
  function floorKeyOf(v) {         /* '1F' · '지상1층' · '1/-층' → '1', 'B1' → 'B1', '단독' → 'D' */
    var s = String(v || '').trim();
    if (!s) { return ''; }
    if (/단독|건물\s*전체|전체/.test(s)) { return 'D'; }
    var bm = s.match(/^B\s*(\d+)/i) || s.match(/지하\s*(\d+)/);
    if (bm) { return 'B' + Number(bm[1]); }
    if (/지하/i.test(s)) { return 'B'; }
    var m = s.match(/(\d+)/);
    return m ? String(Number(m[1])) : '';
  }
  function wonMan(v) {             /* '9억 5,000만' · '1,800만' · '180' → 만원 숫자 */
    var s = String(v == null ? '' : v).replace(/\uC6D0/g, '').replace(/\s/g, '');
    if (!s) { return 0; }
    var eok = s.match(/([\d.,]+)\uC5B5/), man = s.match(/([\d.,]+)\uB9CC/);
    var t = 0;
    if (eok) { t += parseFloat(eok[1].replace(/,/g, '')) * 10000; }
    if (man) { t += parseFloat(man[1].replace(/,/g, '')); }
    if (!eok && !man) { var n = s.match(/([\d.,]+)/); if (n) { t = parseFloat(n[1].replace(/,/g, '')); } }
    return (isFinite(t) && t) ? Math.round(t) : 0;
  }
  function priceKeyOf(v) {         /* '1,800만/180만' 과 '1,800/180' 을 같은 값으로 */
    var p = String(v || '').replace(/^(매매|전세|월세|단기)\s*/, '');
    var bits = p.split('/');
    if (bits.length >= 2) { return wonMan(bits[0]) + '/' + wonMan(bits[1]); }
    return String(wonMan(p));
  }
  function tradeKeyOf(v) {
    var s = String(v == null ? '' : v);
    var m = s.match(/(매매|전세|월세|단기)/);
    return m ? m[1] : s.trim();
  }

  function dedupeKeyOf(d) {
    var tail = '|' + tradeKeyOf(d.trade) + '|' + priceKeyOf(d.price)
             + '|' + areaKeyOf(d.land) + '|' + areaKeyOf(d.floorArea) + '|' + floorKeyOf(d.floor);
    if (d.lat && d.lng) {
      return 'C|' + Number(d.lat).toFixed(4) + ',' + Number(d.lng).toFixed(4) + tail;
    }
    if (d.dong && d.sub) { return 'T|' + d.dong + '|' + d.sub + tail; }
    return '';
  }

  function addBrokers(rep, brokers) {
    if (!brokers) { return; }
    var have = rep.brokers ? rep.brokers.split(' / ') : [];
    brokers.split(' / ').forEach(function (b) {
      if (b && have.indexOf(b) < 0) { have.push(b); }
    });
    rep.brokers = have.join(' / ');
  }

  function harvest() {
    var added = 0;
    cards().forEach(function (li) {
      var d = parse(li);
      if (!d) { return; }
      var k = d.id || (d.dong + '|' + d.sub + '|' + d.price + '|' + d.land + '|' + d.floorArea + '|' + d.floor + '|' + d.brokers + '|' + d.desc);
      if (seen[k]) {
        if (d.brokers && d.brokers.length > seen[k].brokers.length) { seen[k].brokers = d.brokers; }
        return;
      }
      var dk = dedupeKeyOf(d);
      if (dk && seenDup[dk] && seen[seenDup[dk]]) {
        var rep = seen[seenDup[dk]];
        addBrokers(rep, d.brokers);
        if (!rep.desc && d.desc) { rep.desc = d.desc; }
        if (!rep.owner && d.owner) { rep.owner = d.owner; }
        if (!rep.addr && d.addr) { rep.addr = d.addr; }
        if (!rep.floor && d.floor) { rep.floor = d.floor; }
        if (!rep.price && d.price) { rep.price = d.price; }
        rep.same = (rep.same || 1) + 1;      /* 몇 곳이 올렸는지 */
        if (k && !mergedIds[k]) { mergedIds[k] = 1; dupMerged++; }
        return;
      }
      seen[k] = d;
      order.push(k);
      if (dk) { seenDup[dk] = k; }
      added++;
    });
    return added;
  }

  function cell(v) {
    v = v == null ? '' : String(v);
    if (/[",\n\r]/.test(v)) { return '"' + v.split('"').join('""') + '"'; }
    return v;
  }
  function stamp() {
    var d = new Date();
    function p(n) { return (n > 9 ? '' : '0') + n; }
    return '' + d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()) + '_' + p(d.getHours()) + p(d.getMinutes());
  }
  function save(list) {
    var head = ['\uB9E4\uBB3C\uBC88\uD638', '\uAC70\uB798\uAD6C\uBD84', '\uAC00\uACA9', '\uB3D9', '\uC8FC\uC18C', '\uB9E4\uBB3C\uBA85', '\uC6A9\uB3C4', '\uC0AC\uC6A9\uC2B9\uC778(\uC5F0\uCC28)', '\uB300\uC9C0\uBA74\uC801(\u33A1)', '\uC5F0\uBA74\uC801(\u33A1)', '\uCE35', '\uC911\uAC1C\uC0AC', '\uAD6C\uBD84', '\uD655\uC778\uC77C', '\uC911\uBCF5\uB4F1\uB85D', '\uC18C\uC720\uC790', '\uC124\uBA85', '\uC704\uB3C4', '\uACBD\uB3C4', '\uC9C0\uB3C4\uB9C1\uD06C', '\uB9E4\uBB3CURL'];
    var rows = [head.join(',')];
    list.forEach(function (d) {
      rows.push([d.id, d.trade, d.price, d.dong, d.addr || '', d.sub, d.use, d.built, d.land, d.floorArea, d.floor, d.brokers, d.kind, d.day, d.dup ? d.dup + '\uACF3' : '', d.owner, d.desc, d.lat, d.lng, d.mapUrl, d.url].map(cell).join(','));
    });
    var blob = new Blob(['\ufeff' + rows.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
    var name = 'naver_listings_' + stamp() + '.csv';
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 5000);
    return name;
  }

  function listBtn() {
    var b = document.querySelector('button[data-nlog-area="map_listbutton.article"]');
    if (b) { return b; }
    var all = [].slice.call(document.querySelectorAll('button'));
    for (var i = 0; i < all.length; i++) {
      var t = String(all[i].textContent || '').replace(/\s/g, '');
      if (/^\uB9E4\uBB3C[\d,]*\uAC1C$/.test(t) && all[i].getAttribute('aria-pressed') !== null) { return all[i]; }
    }
    return null;
  }
  function openList() {
    var b = listBtn();
    if (!b) { return false; }
    if (String(b.getAttribute('aria-pressed')) === 'true') { return true; }
    b.click();
    return true;
  }
  function sleep(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function waitCards(limit) {
    var t0 = Date.now();
    return new Promise(function (res) {
      var iv = setInterval(function () {
        if (cards().length) { clearInterval(iv); res(true); }
        else if (Date.now() - t0 > limit) { clearInterval(iv); res(false); }
      }, 200);
    });
  }

  (async function () {
    try {
      if (!cards().length) {
        say('\uB9E4\uBB3C \uBAA9\uB85D\uC744 \uC5EC\uB294 \uC911...');
        openList();
        if (!(await waitCards(8000))) {
          finish('\uC9C0\uB3C4\uC5D0\uC11C [\uB9E4\uBB3C N\uAC1C]\uB97C \uD55C \uBC88 \uB20C\uB7EC \uC67C\uCABD \uBAA9\uB85D\uC774 \uBCF4\uC774\uAC8C \uD55C \uB4A4, \uB2E4\uC2DC \uBC84\uD2BC\uC744 \uB20C\uB7EC \uC8FC\uC138\uC694.', 15000);
          alert('\uB9E4\uBB3C \uBAA9\uB85D\uC744 \uCC3E\uC9C0 \uBABB\uD588\uC5B4\uC694.\n\n\uC9C0\uB3C4 \uC544\uB798\uCABD [\uB9E4\uBB3C N\uAC1C] \uBC84\uD2BC\uC744 \uB20C\uB7EC \uC67C\uCABD\uC5D0 \uBAA9\uB85D\uC774 \uBCF4\uC774\uAC8C \uD55C \uB4A4 \uB2E4\uC2DC \uB20C\uB7EC \uC8FC\uC138\uC694.');
          return;
        }
      }
      var sc = scrollerOf();
      harvest();
      var round = 0, stale = 0;
      while (sc) {
        if (round > 400) { break; }
        var before = sc.scrollHeight;
        sc.scrollTop = sc.scrollHeight;
        await sleep(450);
        var add = harvest();
        var grew = sc.scrollHeight > before + 5;
        if (grew && add === 0) { await sleep(600); add += harvest(); grew = sc.scrollHeight > before + 5; }
        round++;
        say('\uB9E4\uBB3C \uBAA8\uC73C\uB294 \uC911... ' + order.length + '\uAC74');
        if (!add && !grew) { stale++; if (stale >= 3) { break; } }
        else { stale = 0; }
      }
      harvest();
      if (!order.length) {
        finish('\uB9E4\uBB3C\uC744 \uCC3E\uC9C0 \uBABB\uD588\uC5B4\uC694. \uBAA9\uB85D\uC774 \uBCF4\uC774\uB294 \uC0C1\uD0DC\uC5D0\uC11C \uB2E4\uC2DC \uB20C\uB7EC \uC8FC\uC138\uC694.', 15000);
        return;
      }
      var list = order.map(function (k) { return seen[k]; });
      var fname = save(list);
      var noPos = list.filter(function (d) { return !d.lat; }).length;
      window.__nbgResult = { count: list.length, file: fname, rows: list, dupMerged: dupMerged, noPos: noPos };
      var extra = '';
      if (dupMerged) { extra += ' · \uC911\uBCF5 ' + dupMerged + '\uAC74 \uD569\uCE68'; }
      if (noPos) { extra += ' · \uC704\uCE58\uC815\uBCF4 \uC5C6\uB294 \uB9E4\uBB3C ' + noPos + '\uAC74'; }
      finish('\uC644\uB8CC! \uB9E4\uBB3C ' + list.length + '\uAC74\uC744 \uD30C\uC77C\uB85C \uC800\uC7A5\uD588\uC5B4\uC694 (' + fname + ')' + extra, 14000);
    } catch (e) {
      window.__nbgRun = 0;
      finish('\uBB38\uC81C\uAC00 \uC0DD\uACBC\uC5B4\uC694: ' + (e && e.message ? e.message : e), 15000);
    }
  })();
})();
