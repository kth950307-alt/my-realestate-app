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

  /* new site: the card component receives the article object as a prop */
  function finArticle(li) {
    var rk = Object.keys(li).find(function (k) { return k.indexOf('__react') === 0; });
    if (!rk) { return null; }
    var f = li[rk];
    for (var i = 0; i < 8 && f; i++) {
      var p = f.memoizedProps;
      if (p && p.representativeArticleInfo) { return p.representativeArticleInfo; }
      f = f.return;
    }
    return null;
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
    var dong = '', sub = name, dm = name.match(/^(\S+(?:\uB3D9|\uAC00|\uC74D|\uBA74|\uB9AC))\s+(.+)$/);
    if (dm) { dong = dm[1]; sub = dm[2]; }
    var area = sums[2] || '', land = '', floorArea = '';
    var am = area.match(/\uB300\uC9C0\s*([\d.,]+)\s*\u33A1/);
    if (am) { land = am[1]; }
    var fm = area.match(/\uC5F0\uBA74\uC801\s*([\d.,]+)/);
    if (fm) { floorArea = fm[1]; }
    var tm = price.match(/^(\uB9E4\uB9E4|\uC804\uC138|\uC6D4\uC138|\uB2E8\uAE30)/);
    var art = finArticle(li);
    var co = (art && art.address && art.address.coordinates) ? art.address.coordinates : null;
    var lat = (co && co.yCoordinate != null) ? String(co.yCoordinate) : '';
    var lng = (co && co.xCoordinate != null) ? String(co.xCoordinate) : '';
    var label = (dong ? dong + ' ' : '') + (sub || '');
    var mapUrl = (lat && lng) ? ('https://map.kakao.com/link/map/' + encodeURIComponent(label || '\uACF5\uC7A5') + ',' + lat + ',' + lng) : '';
    var id = articleId(li) || ((art && art.articleNumber) ? String(art.articleNumber) : '');
    return { id: id, url: id ? 'https://fin.land.naver.com/articles/' + id : '', mapUrl: mapUrl, lat: lat, lng: lng, trade: tm ? tm[1] : '', price: price, dong: dong, sub: sub, use: sums[0] || '', built: sums[1] || '', land: land, floorArea: floorArea, floor: sums[3] || '', brokers: bs.join(' / '), owner: owner, kind: kind, day: day, dup: gm ? gm[1] : '', desc: tx(fld(li, 'text-comment')) };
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
    var dm = desc.match(/(\S+(?:\uB3D9|\uAC00|\uC74D|\uBA74|\uB9AC))/);
    if (dm) { dong = dm[1]; }
    return { id: id, url: artUrl, mapUrl: mapUrl, lat: lat, lng: lng, trade: trade, price: price, dong: dong, sub: sub, use: use, built: built, land: land, floorArea: floorArea, floor: floor, brokers: bs.join(' / '), owner: owner, kind: kind, day: day, dup: dup, desc: desc };
  }

  function parse(li) { return li.tagName === 'LI' ? parseFin(li) : parseNew(li); }

  var seen = {}, order = [];
  function harvest() {
    var added = 0;
    cards().forEach(function (li) {
      var d = parse(li);
      if (!d) { return; }
      var k = d.id || (d.dong + '|' + d.sub + '|' + d.price + '|' + d.land + '|' + d.floorArea + '|' + d.floor + '|' + d.brokers + '|' + d.desc);
      if (!seen[k]) { seen[k] = d; order.push(k); added++; }
      else if (d.brokers && d.brokers.length > seen[k].brokers.length) { seen[k].brokers = d.brokers; }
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
    var head = ['\uB9E4\uBB3C\uBC88\uD638', '\uAC70\uB798\uAD6C\uBD84', '\uAC00\uACA9', '\uB3D9', '\uB9E4\uBB3C\uBA85', '\uC6A9\uB3C4', '\uC0AC\uC6A9\uC2B9\uC778(\uC5F0\uCC28)', '\uB300\uC9C0\uBA74\uC801(\u33A1)', '\uC5F0\uBA74\uC801(\u33A1)', '\uCE35', '\uC911\uAC1C\uC0AC', '\uAD6C\uBD84', '\uD655\uC778\uC77C', '\uC911\uBCF5\uB4F1\uB85D', '\uC18C\uC720\uC790', '\uC124\uBA85', '\uC704\uB3C4', '\uACBD\uB3C4', '\uC9C0\uB3C4\uB9C1\uD06C', '\uB9E4\uBB3CURL'];
    var rows = [head.join(',')];
    list.forEach(function (d) {
      rows.push([d.id, d.trade, d.price, d.dong, d.sub, d.use, d.built, d.land, d.floorArea, d.floor, d.brokers, d.kind, d.day, d.dup ? d.dup + '\uACF3' : '', d.owner, d.desc, d.lat, d.lng, d.mapUrl, d.url].map(cell).join(','));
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
      window.__nbgResult = { count: list.length, file: fname, rows: list };
      finish('\uC644\uB8CC! \uB9E4\uBB3C ' + list.length + '\uAC74\uC744 \uD30C\uC77C\uB85C \uC800\uC7A5\uD588\uC5B4\uC694 (' + fname + ')', 12000);
    } catch (e) {
      window.__nbgRun = 0;
      finish('\uBB38\uC81C\uAC00 \uC0DD\uACBC\uC5B4\uC694: ' + (e && e.message ? e.message : e), 15000);
    }
  })();
})();
