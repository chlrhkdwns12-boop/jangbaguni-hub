/* ============================================================
   장바구니 — 큐레이션 허브
   하는 일: ① data/products.json 동기화(링크·상태·가격)
            ② 컬렉션·가격대 필터 ③ 검색 ④ 정렬
   하지 않는 일: 자동 클릭·외부 요청·추적·쿠키 (0개)
   ============================================================ */
(function () {
  'use strict';

  var grid = document.getElementById('grid');
  if (!grid) { return; }

  var cards = Array.prototype.slice.call(grid.querySelectorAll('.card'));
  var tabsWrap = document.getElementById('tabs');
  var note = document.getElementById('result-note');
  var empty = document.getElementById('empty');
  var qInput = document.getElementById('q');
  var qClear = document.getElementById('q-clear');
  var sortSel = document.getElementById('sort');
  var chipWrap = document.querySelector('.chips');
  var toast = document.getElementById('toast');
  var FALLBACK_LINK = 'https://link.coupang.com/a/jy1yV9NbOu';

  var state = { collection: 'all', band: 'all', q: '', sort: 'default' };
  var collectionName = {};

  cards.forEach(function (card, i) {
    if (!card.dataset.priority) { card.dataset.priority = String(i); }
    if (card.dataset.id) { card.dataset.id = card.dataset.id.trim(); }
  });

  /* ---------- ① data/products.json 동기화 ---------- */
  function searchBlob(p) {
    var parts = [
      p.title, p.title_short, p.why_line, p.sub_category, p.coupang_search,
      collectionName[p.collection] || '', (p.tags || []).join(' '), (p.specs || []).join(' ')
    ];
    return parts.filter(Boolean).join(' ').replace(/\s+/g, ' ').trim().toLowerCase();
  }

  function money(p) {
    if (p.price_display) { return p.price_display; }
    if (typeof p.price === 'number') { return p.price.toLocaleString('ko-KR') + '원'; }
    return '가격 확인 필요';
  }

  /* U1 — 링크가 없는 카드는 '보기'가 아니라 '찾기'. 어느 검색어로 찾을지까지 문구에 담는다. */
  function noteFor(status, keyword) {
    var searchHint = keyword ? '쿠팡 홈으로 이동 → 검색창에 \'' + keyword + '\'' : '쿠팡 홈으로 이동';
    if (status === 'active') { return '쿠팡 상품 페이지로 이동 (새 창)'; }
    if (status === 'sold_out') { return '품절 · 판매처에서 확인'; }
    if (status === 'expired') { return '판매 종료 · ' + searchHint; }
    return '링크 준비중 · ' + searchHint;
  }

  function btnLabelFor(status) {
    if (status === 'active') { return '쿠팡에서 보기'; }
    if (status === 'sold_out') { return '판매처 확인'; }
    return '쿠팡에서 찾기';
  }

  /* U4·U5 — 카드의 검색어 줄과 복사 버튼을 데이터 값으로 맞춘다. */
  function syncSearchRow(card, p) {
    var kw = (p.coupang_search || '').trim();
    var row = card.querySelector('.srch');
    var word = card.querySelector('.srch-word');
    var copy = card.querySelector('.srch-copy');
    if (!kw) {
      if (row) { row.hidden = true; }
      return;
    }
    if (row) { row.hidden = false; }
    if (word) { word.textContent = kw; }
    if (copy) {
      copy.dataset.copy = kw;
      copy.setAttribute('aria-label', (p.title || '') + ' 쿠팡 검색어 복사');
      if (copy.dataset.copied === 'true') { copy.textContent = '복사됨'; }
    }
  }

  function syncCard(card, p) {
    var status = p.link_status || 'pending';
    var link = ((status === 'active' || status === 'sold_out') && p.link) ? p.link : (p.fallback_link || FALLBACK_LINK);
    var btn = card.querySelector('.btn');
    var label = btn ? btn.querySelector('.btn-label') : null;
    var badge = card.querySelector('[data-role="status"]');
    var linknote = card.querySelector('.linknote');
    var priceEl = card.querySelector('.price');

    card.dataset.status = status;
    card.dataset.price = (p.price === null || p.price === undefined) ? '' : String(p.price);
    card.dataset.fee = String(p.estimated_fee_krw || 0);
    card.dataset.search = searchBlob(p);

    if (btn) {
      var btnLabel = btnLabelFor(status);
      btn.setAttribute('href', link);
      btn.dataset.status = status;
      if (label) { label.textContent = btnLabel; }
      btn.setAttribute('aria-label', (p.title || '') + ' — ' + btnLabel + ' (새 창)');
    }

    if (badge) {
      if (status === 'active') {
        badge.hidden = true;
      } else {
        badge.hidden = false;
        badge.className = 'badge ' +
          (status === 'sold_out' ? 'badge-soldout' : status === 'expired' ? 'badge-expired' : 'badge-pending');
        badge.textContent = status === 'sold_out' ? '품절' : status === 'expired' ? '판매 종료' : '링크 준비중';
      }
    }

    if (linknote) {
      linknote.textContent = noteFor(status, (p.coupang_search || '').trim());
    }

    syncSearchRow(card, p);

    if (priceEl) {
      priceEl.textContent = money(p);
      var small = document.createElement('small');
      small.textContent = (p.price_note || '조회 시점 기준') + (p.price_checked_at ? ' · ' + p.price_checked_at : '');
      priceEl.appendChild(small);
    }
  }

  function syncCounts() {
    var counts = { all: cards.length };
    cards.forEach(function (card) {
      var id = card.dataset.collection;
      counts[id] = (counts[id] || 0) + 1;
    });
    Array.prototype.forEach.call(document.querySelectorAll('[data-count]'), function (el) {
      var key = el.getAttribute('data-count');
      el.textContent = String(counts[key] || 0);
    });
  }

  function loadData() {
    if (typeof window.fetch !== 'function') { return; }
    fetch('data/products.json', { cache: 'no-store' })
      .then(function (res) {
        if (!res.ok) { throw new Error('HTTP ' + res.status); }
        return res.json();
      })
      .then(function (data) {
        var byId = {};
        (data.collections || []).forEach(function (c) { collectionName[c.id] = c.name; });
        (data.products || []).forEach(function (p) { byId[p.product_id] = p; });
        var missing = [];
        cards.forEach(function (card) {
          var p = byId[card.dataset.id];
          if (p) { syncCard(card, p); } else { missing.push(card.dataset.id); }
        });
        if (missing.length) {
          console.warn('[장바구니] 데이터에 없는 카드(정적 HTML이 오래됨): ' + missing.join(', ') +
            ' — build/build_static.py 를 실행하세요.');
        }
        syncCounts();
        apply();
      })
      .catch(function (err) {
        console.warn('[장바구니] data/products.json 을 읽지 못해 정적 HTML로 표시합니다: ' + err.message);
        apply();
      });
  }

  /* ---------- ②③④ 필터·검색·정렬 ---------- */
  function priceOf(card) {
    var v = parseFloat(card.dataset.price);
    return isNaN(v) ? null : v;
  }

  function inBand(price) {
    if (state.band === 'all') { return true; }
    if (price === null) { return false; }
    if (state.band === 'low') { return price <= 20000; }
    if (state.band === 'mid') { return price > 20000 && price < 100000; }
    if (state.band === 'high') { return price >= 100000; }
    return true;
  }

  function matches(card) {
    if (state.collection !== 'all' && card.dataset.collection !== state.collection) { return false; }
    if (!inBand(priceOf(card))) { return false; }
    if (state.q && (card.dataset.search || '').indexOf(state.q) === -1) { return false; }
    return true;
  }

  function num(card, key) {
    var v = parseFloat(card.dataset[key]);
    return isNaN(v) ? -1 : v;
  }

  function compare(a, b) {
    if (state.sort === 'price-asc') { return num(a, 'price') - num(b, 'price'); }
    if (state.sort === 'price-desc') { return num(b, 'price') - num(a, 'price'); }
    if (state.sort === 'fee') { return (num(b, 'fee') - num(a, 'fee')) || (num(a, 'priority') - num(b, 'priority')); }
    return num(a, 'priority') - num(b, 'priority');
  }

  function apply() {
    var shown = 0;
    var visible = [];
    cards.forEach(function (card) {
      var ok = matches(card);
      card.hidden = !ok;
      if (ok) { shown += 1; visible.push(card); }
    });
    visible.sort(compare).forEach(function (card) { grid.appendChild(card); });

    if (note) {
      var total = cards.length;
      var pending = cards.filter(function (c) { return c.dataset.status === 'pending'; }).length;
      if (shown === total) {
        note.textContent = '총 ' + total + '개 · ' + (pending ? '링크 준비중 ' + pending + '개' : '상품 링크 연결됨');
      } else {
        note.textContent = '조건에 맞는 상품 ' + shown + '개 / 전체 ' + total + '개';
      }
    }
    if (empty) { empty.hidden = shown !== 0; }
  }

  function selectCollection(id, opts) {
    state.collection = id;
    Array.prototype.forEach.call(tabsWrap.querySelectorAll('.tab'), function (tab) {
      tab.setAttribute('aria-pressed', String(tab.dataset.collection === id));
    });
    if (!opts || !opts.silent) {
      try {
        var url = new URL(window.location.href);
        if (id === 'all') { url.searchParams.delete('c'); } else { url.searchParams.set('c', id); }
        window.history.replaceState(null, '', url.href);
      } catch (e) { /* file:// 등에서는 주소를 바꾸지 않는다 */ }
    }
    apply();
  }

  function setBand(id) {
    state.band = id;
    Array.prototype.forEach.call(chipWrap.querySelectorAll('.chip[data-band]'), function (chip) {
      chip.setAttribute('aria-pressed', String(chip.dataset.band === id));
    });
    apply();
  }

  function setQuery(value, opts) {
    state.q = value.trim().toLowerCase();
    if (qClear) { qClear.hidden = !state.q; }
    if (!opts || !opts.silent) {
      try {
        var url = new URL(window.location.href);
        var raw = value.trim();
        if (raw) { url.searchParams.set('q', raw); } else { url.searchParams.delete('q'); }
        window.history.replaceState(null, '', url.href);
      } catch (e) { /* file:// 등에서는 주소를 바꾸지 않는다 */ }
    }
    apply();
  }

  /* U5 — 검색어 원클릭 복사(클립보드 API → 안 되면 임시 입력창 방식) */
  var toastTimer = null;
  function showToast(message) {
    if (!toast) { return; }
    toast.textContent = message;
    toast.hidden = false;
    toast.classList.add('show');
    if (toastTimer) { clearTimeout(toastTimer); }
    toastTimer = setTimeout(function () {
      toast.classList.remove('show');
      toastTimer = setTimeout(function () { toast.hidden = true; }, 200);
    }, 1800);
  }

  function legacyCopy(text) {
    var area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.top = '-1000px';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    document.body.removeChild(area);
    return ok;
  }

  function copyText(text) {
    return new Promise(function (resolve) {
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(function () { resolve(true); }, function () {
          resolve(legacyCopy(text));
        });
        return;
      }
      resolve(legacyCopy(text));
    });
  }

  grid.addEventListener('click', function (ev) {
    var btn = ev.target.closest('.srch-copy');
    if (!btn) { return; }
    ev.preventDefault();
    var text = btn.dataset.copy || '';
    if (!text) { return; }
    copyText(text).then(function (ok) {
      if (!ok) {
        showToast('복사가 안 되면 검색어를 길게 눌러 직접 복사해 주세요.');
        return;
      }
      btn.dataset.copied = 'true';
      btn.textContent = '복사됨';
      showToast('검색어 복사됨 · 쿠팡 검색창에 붙여넣기');
      setTimeout(function () {
        btn.dataset.copied = 'false';
        btn.textContent = '복사';
      }, 1800);
    });
  });

  /* F5 — '이번 주 먼저 볼 3종' 칩: 지금 필터(검색·가격대·컬렉션)에 가려진 카드라면
     필터를 모두 풀고 그 카드(#product_id)로 이동한다. 카드가 보이면 기본 앵커 이동 그대로. */
  var pick3 = document.querySelector('.pick3');
  if (pick3) {
    pick3.addEventListener('click', function (ev) {
      var chip = ev.target.closest('.pick3-chip');
      if (!chip || !chip.dataset.pick) { return; }
      var target = document.getElementById(chip.dataset.pick);
      if (!target || !target.hidden) { return; }
      ev.preventDefault();
      if (qInput) { qInput.value = ''; }
      setQuery('', { silent: true });
      setBand('all');
      selectCollection('all', { silent: true });
      try { window.history.replaceState(null, '', '#' + chip.dataset.pick); } catch (e) { /* 무시 */ }
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  }

  /* 이벤트 */
  tabsWrap.addEventListener('click', function (ev) {
    var tab = ev.target.closest('.tab');
    if (tab && tab.dataset.collection) { selectCollection(tab.dataset.collection); }
  });

  chipWrap.addEventListener('click', function (ev) {
    var chip = ev.target.closest('.chip[data-band]');
    if (chip) { setBand(chip.dataset.band); }
  });

  empty.addEventListener('click', function (ev) {
    var btn = ev.target.closest('[data-suggest]');
    if (!btn) { return; }
    if (qInput) { qInput.value = ''; }
    setQuery('');
    setBand('all');
    selectCollection(btn.dataset.suggest);
    window.scrollTo({ top: grid.getBoundingClientRect().top + window.pageYOffset - 140, behavior: 'smooth' });
  });

  if (qInput) {
    qInput.addEventListener('input', function () { setQuery(qInput.value); });
    qInput.addEventListener('search', function () { setQuery(qInput.value); });
  }
  if (qClear) {
    qClear.addEventListener('click', function () {
      if (qInput) { qInput.value = ''; qInput.focus(); }
      setQuery('');
    });
  }
  if (sortSel) {
    sortSel.addEventListener('change', function () {
      state.sort = sortSel.value;
      apply();
    });
  }

  document.addEventListener('keydown', function (ev) {
    var tag = (ev.target.tagName || '').toLowerCase();
    var typing = tag === 'input' || tag === 'select' || tag === 'textarea';
    if (ev.key === '/' && !typing) {
      ev.preventDefault();
      if (qInput) { qInput.focus(); }
    } else if (ev.key === 'Escape' && document.activeElement === qInput) {
      if (qInput) { qInput.value = ''; }
      setQuery('');
    }
  });

  /* 시작 — ?c= 컬렉션과 ?q= 검색어를 함께 읽어 바로 적용한다(U3). */
  try {
    var params = new URL(window.location.href).searchParams;
    var initialC = params.get('c');
    var initialQ = params.get('q');
    if (initialQ) {
      if (qInput) { qInput.value = initialQ; }
      setQuery(initialQ, { silent: true });
    }
    if (initialC && tabsWrap.querySelector('.tab[data-collection="' + initialC + '"]')) {
      selectCollection(initialC, { silent: true });
    } else {
      syncCounts();
      apply();
    }
  } catch (e) {
    syncCounts();
    apply();
  }
  loadData();
}());
