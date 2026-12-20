/* Comparador público de rede credenciada.
   Os dados de cada página vêm de <script type="application/json" id="cfg">, gerado por scripts/gerar_site.py. */
(function () {
  'use strict';
  var CFG = JSON.parse(document.getElementById('cfg').textContent);
  var MODE = document.body.dataset.mode; // 'rede' | 'consultoria' | 'hub'
  var CID = CFG.cidade || null;
  var OPS = (CID && CID.operadoras) || [];
  var REDE = CFG.rede || [];
  var SUG = CFG.sugestoes || [];
  var CATS = { Hospital: 'Hospital', Clinica: 'Clínica', Lab: 'Laboratório', Imagem: 'Imagem / Diagnóstico' };
  var PAGE = 24;

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var esc = function (s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };
  var norm = function (s) { return String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim(); };
  var opName = function (o) { return o.marca + (o.produto ? ' ' + o.produto : ''); };

  var BYID = {};
  REDE.forEach(function (d) {
    d._n = norm(d.n + ' ' + (d.e || ''));
    d._name = norm(d.n);
    d._c = d.p.reduce(function (a, b) { return a + b; }, 0);
    BYID[d.id] = d;
  });

  /* ---------- lista do usuário (localStorage + link compartilhável) ---------- */
  var KEY = 'lista:' + (CID ? CID.slug : 'hub');
  var list = [];
  function loadList() {
    var h = location.hash.match(/lista=([^&]+)/);
    var raw = null;
    if (h) {
      raw = decodeURIComponent(h[1]).split(',').map(function (t) {
        return t.indexOf('t:') === 0 ? { t: t.slice(2) } : { id: t };
      });
    } else {
      try { raw = JSON.parse(localStorage.getItem(KEY) || '[]'); } catch (e) { raw = []; }
    }
    list = (raw || []).filter(function (x) { return (x.id && BYID[x.id]) || (x.t && x.t.length < 120); }).slice(0, 30);
  }
  function saveList() {
    try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) { /* modo privado */ }
    if (location.hash) history.replaceState(null, '', location.pathname + location.search);
  }
  function inList(id) { return list.some(function (x) { return x.id === id; }); }
  function addItem(item) {
    if (item.id && inList(item.id)) return;
    if (item.t && list.some(function (x) { return x.t && norm(x.t) === norm(item.t); })) return;
    if (list.length >= 30) return;
    list.push(item); saveList(); renderAll();
    announce((item.id ? BYID[item.id].n : item.t) + ' adicionado à sua lista');
  }
  function removeAt(i) { var it = list[i]; list.splice(i, 1); saveList(); renderAll(); announce((it.id ? BYID[it.id].n : it.t) + ' removido'); }
  function toggle(id) { var i = list.findIndex(function (x) { return x.id === id; }); if (i >= 0) removeAt(i); else addItem({ id: id }); }
  function itemName(x) { return x.id ? BYID[x.id].n : x.t; }

  var live = $('#live');
  function announce(t) { if (live) { live.textContent = ''; setTimeout(function () { live.textContent = t; }, 30); } }

  /* ---------- ranking de planos ---------- */
  function ranking() {
    var known = list.filter(function (x) { return x.id; }).map(function (x) { return BYID[x.id]; });
    return OPS.map(function (o, i) {
      var cov = known.filter(function (d) { return d.p[i]; });
      var miss = known.filter(function (d) { return !d.p[i]; });
      var totalHosp = REDE.filter(function (d) { return d.c === 'Hospital' && d.p[i]; }).length;
      var total = REDE.filter(function (d) { return d.p[i]; }).length;
      return { o: o, i: i, cov: cov.length, n: known.length, miss: miss, totalHosp: totalHosp, total: total };
    }).sort(function (a, b) { return (b.cov - a.cov) || (b.totalHosp - a.totalHosp) || (b.total - a.total); });
  }
  function bestPlans() {
    var r = ranking();
    if (!r.length || !r[0].n) return [];
    var top = r[0].cov;
    if (!top) return [];
    return r.filter(function (x) { return x.cov === top; });
  }

  function renderSide() {
    var box = $('#mylist');
    if (!box) return;
    box.innerHTML = list.map(function (x, i) {
      return '<span class="tag' + (x.t ? ' free' : '') + '"><span title="' + esc(itemName(x)) + '">' + esc(itemName(x)) +
        '</span><button type="button" data-rm="' + i + '" aria-label="Remover ' + esc(itemName(x)) + '">×</button></span>';
    }).join('');
    $$('[data-rm]', box).forEach(function (b) { b.onclick = function () { removeAt(+b.dataset.rm); }; });

    var rk = $('#rank');
    if (rk) {
      var r = ranking();
      var known = r.length ? r[0].n : 0;
      var free = list.filter(function (x) { return x.t; }).length;
      var head = $('#rank-h');
      if (!known) {
        head.textContent = 'Hospitais na rede de cada plano';
        var mx = Math.max.apply(null, r.map(function (x) { return x.totalHosp; }).concat([1]));
        rk.innerHTML = r.map(function (x) {
          return '<div class="rk"><div class="rk-top"><span class="rk-nm"><i style="background:' + esc(x.o.cor) + '"></i>' + esc(x.o.marca) +
            (x.o.produto ? ' <small>' + esc(x.o.produto) + '</small>' : '') + '</span><span class="rk-sc">' + x.totalHosp + ' hospitais</span></div>' +
            '<div class="rk-bar"><b style="width:' + (100 * x.totalHosp / mx) + '%;background:' + esc(x.o.cor) + '"></b></div>' +
            '<div class="rk-miss">' + x.total + ' estabelecimentos no total</div></div>';
        }).join('');
      } else {
        head.textContent = 'Quais planos atendem a sua lista';
        rk.innerHTML = r.map(function (x) {
          var all = x.cov === x.n;
          return '<div class="rk"><div class="rk-top"><span class="rk-nm"><i style="background:' + esc(x.o.cor) + '"></i>' + esc(x.o.marca) +
            (x.o.produto ? ' <small>' + esc(x.o.produto) + '</small>' : '') + (all ? '<span class="badge-all">ATENDE TUDO</span>' : '') +
            '</span><span class="rk-sc">' + x.cov + ' de ' + x.n + '</span></div>' +
            '<div class="rk-bar"><b style="width:' + (100 * x.cov / x.n) + '%;background:' + esc(x.o.cor) + '"></b></div>' +
            (x.miss.length ? '<div class="rk-miss">Fora da rede: ' + x.miss.map(function (d) { return esc(d.n); }).join(', ') + '</div>' : '') +
            '</div>';
        }).join('') + (free ? '<div class="rk-miss" style="padding:6px 0 10px">' + free + ' item(ns) da sua lista não estão na nossa base. O especialista confere para você.</div>' : '');
      }
    }
    var cnt = $('#side-count');
    if (cnt) cnt.textContent = list.length ? list.length + (list.length === 1 ? ' item' : ' itens') : 'vazia';
    renderMbar();
  }

  function renderMbar() {
    var m = $('#mbar-info');
    if (!m) return;
    if (!list.length) { m.innerHTML = '<b>Cotação sem compromisso</b>Fale com um especialista no WhatsApp'; return; }
    var bp = bestPlans();
    if (MODE === 'rede' && bp.length) {
      var x = bp[0];
      m.innerHTML = '<b>' + esc(opName(x.o)) + (bp.length > 1 ? ' +' + (bp.length - 1) : '') + '</b>atende ' + x.cov + ' de ' + x.n + ' da sua lista';
    } else {
      m.innerHTML = '<b>Sua lista: ' + list.length + (list.length === 1 ? ' item' : ' itens') + '</b>Receba a comparação no WhatsApp';
    }
  }

  /* ---------- busca com sugestões ---------- */
  function setupFinder() {
    var input = $('#q'), box = $('#suggest');
    if (!input) return;
    var opts = [], idx = -1;
    function close() { box.hidden = true; input.setAttribute('aria-expanded', 'false'); idx = -1; }
    function choose(o) {
      if (!o) return;
      addItem(o.id ? { id: o.id } : { t: o.t });
      input.value = ''; close(); input.focus();
    }
    function show() {
      var q = norm(input.value);
      if (q.length < 2) { close(); return; }
      var words = q.split(/\s+/);
      var found = REDE.filter(function (d) { return words.every(function (w) { return d._n.indexOf(w) >= 0; }); })
        .sort(function (a, b) {
          var sa = (a._name.indexOf(q) === 0 ? 0 : a._name.indexOf(q) >= 0 ? 1 : 2) - (a.c === 'Hospital' ? .5 : 0);
          var sb = (b._name.indexOf(q) === 0 ? 0 : b._name.indexOf(q) >= 0 ? 1 : 2) - (b.c === 'Hospital' ? .5 : 0);
          return sa - sb || b._c - a._c;
        }).slice(0, 8);
      opts = found.map(function (d) { return { id: d.id }; });
      if (!REDE.length && SUG.length) {
        SUG.filter(function (n) { return words.every(function (w) { return norm(n).indexOf(w) >= 0; }); }).slice(0, 8)
          .forEach(function (n) { opts.push({ t: n, sug: 1 }); });
      }
      var raw = input.value.trim().slice(0, 100);
      if (!found.some(function (d) { return d._name === q; }) && !opts.some(function (o) { return o.t && norm(o.t) === q; })) opts.push({ t: raw });
      box.innerHTML = opts.map(function (o, i) {
        if (o.id) {
          var d = BYID[o.id];
          var on = inList(d.id);
          return '<div class="opt" role="option" id="opt' + i + '" data-i="' + i + '" aria-selected="false"><div><div class="nm">' + esc(d.n) +
            '</div><div class="mt">' + esc(CATS[d.c] || d.c) + (d.b.length ? ' · ' + esc(d.b.join(', ')) : '') + ' · ' + d._c + ' de ' + OPS.length + ' planos</div></div>' +
            '<span class="add">' + (on ? 'Na lista ✓' : '+ Adicionar') + '</span></div>';
        }
        if (o.sug) {
          var on2 = list.some(function (x) { return x.t && norm(x.t) === norm(o.t); });
          return '<div class="opt" role="option" id="opt' + i + '" data-i="' + i + '" aria-selected="false"><div><div class="nm">' + esc(o.t) +
            '</div><div class="mt">O especialista confere quais planos atendem</div></div><span class="add">' + (on2 ? 'Na lista ✓' : '+ Adicionar') + '</span></div>';
        }
        return '<div class="opt free" role="option" id="opt' + i + '" data-i="' + i + '" aria-selected="false"><div><div class="nm">Adicionar “' + esc(o.t) + '”</div>' +
          '<div class="mt">' + (MODE === 'rede' ? 'Não achou? Adicione assim mesmo e o especialista confere' : 'O especialista confere quais planos atendem') + '</div></div><span class="add">+ Adicionar</span></div>';
      }).join('');
      $$('.opt', box).forEach(function (el) {
        el.onmousedown = function (e) { e.preventDefault(); choose(opts[+el.dataset.i]); };
      });
      box.hidden = false; input.setAttribute('aria-expanded', 'true'); idx = -1;
    }
    function hl(n) {
      var els = $$('.opt', box); if (!els.length) return;
      idx = (n + els.length) % els.length;
      els.forEach(function (el, i) { el.setAttribute('aria-selected', i === idx ? 'true' : 'false'); });
      input.setAttribute('aria-activedescendant', 'opt' + idx);
      els[idx].scrollIntoView({ block: 'nearest' });
    }
    input.addEventListener('input', show);
    input.addEventListener('focus', show);
    input.addEventListener('blur', function () { setTimeout(close, 120); });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); if (box.hidden) show(); hl(idx + 1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); hl(idx - 1); }
      else if (e.key === 'Enter') {
        e.preventDefault();
        if (idx >= 0) choose(opts[idx]);
        else if (opts.length) choose(opts[0]);
        else if (input.value.trim().length >= 2) choose({ t: input.value.trim().slice(0, 100) });
      } else if (e.key === 'Escape') close();
    });
  }

  function renderQuick() {
    var q = $('#quick');
    if (q && !REDE.length && SUG.length) {
      q.innerHTML = '<span class="l">Hospitais:</span>' + SUG.slice(0, 10).map(function (n, i) {
        var on = list.some(function (x) { return x.t && norm(x.t) === norm(n); });
        return '<button type="button" class="pill" data-s="' + i + '" aria-pressed="' + on + '">' + esc(n) + '</button>';
      }).join('');
      $$('.pill', q).forEach(function (b) {
        b.onclick = function () {
          var n = SUG[+b.dataset.s];
          var i = list.findIndex(function (x) { return x.t && norm(x.t) === norm(n); });
          if (i >= 0) removeAt(i); else addItem({ t: n });
        };
      });
      return;
    }
    if (!q || !REDE.length) return;
    var hs = REDE.filter(function (d) { return d.c === 'Hospital'; }).sort(function (a, b) { return b._c - a._c; }).slice(0, 8);
    q.innerHTML = '<span class="l">Hospitais:</span>' + hs.map(function (d) {
      return '<button type="button" class="pill" data-id="' + esc(d.id) + '" aria-pressed="' + inList(d.id) + '">' + esc(d.n) + '</button>';
    }).join('');
    $$('.pill', q).forEach(function (b) { b.onclick = function () { toggle(b.dataset.id); }; });
  }

  /* ---------- explorar a rede ---------- */
  var ex = { cat: '', bairro: '', op: '', q: '', shown: PAGE };
  function setupExplore() {
    var root = $('#explore');
    if (!root) return;
    var bairros = {};
    REDE.forEach(function (d) { d.b.forEach(function (b) { bairros[b] = (bairros[b] || 0) + 1; }); });
    var cats = {};
    REDE.forEach(function (d) { cats[d.c] = (cats[d.c] || 0) + 1; });
    $('#f-cat').innerHTML = '<option value="">Todas as categorias (' + REDE.length + ')</option>' +
      ['Hospital', 'Clinica', 'Lab', 'Imagem'].filter(function (c) { return cats[c]; }).map(function (c) { return '<option value="' + c + '">' + CATS[c] + ' (' + cats[c] + ')</option>'; }).join('');
    $('#f-bairro').innerHTML = '<option value="">Todos os bairros</option>' +
      Object.keys(bairros).sort(function (a, b) { return a.localeCompare(b, 'pt'); }).map(function (b) { return '<option>' + esc(b) + '</option>'; }).join('');
    $('#f-op').innerHTML = '<option value="">Qualquer plano</option>' + OPS.map(function (o, i) { return '<option value="' + i + '">Aceita ' + esc(opName(o)) + '</option>'; }).join('');
    $('#f-cat').onchange = function () { ex.cat = this.value; ex.shown = PAGE; renderExplore(); };
    $('#f-bairro').onchange = function () { ex.bairro = this.value; ex.shown = PAGE; renderExplore(); };
    $('#f-op').onchange = function () { ex.op = this.value; ex.shown = PAGE; renderExplore(); };
    $('#f-q').oninput = function () { ex.q = norm(this.value); ex.shown = PAGE; renderExplore(); };
    $('#more').onclick = function () { ex.shown += PAGE; renderExplore(); };
  }
  function renderExplore() {
    var root = $('#explore');
    if (!root) return;
    var rows = REDE.filter(function (d) {
      return (!ex.cat || d.c === ex.cat) && (!ex.bairro || d.b.indexOf(ex.bairro) >= 0) &&
        (ex.op === '' || d.p[+ex.op]) && (!ex.q || d._n.indexOf(ex.q) >= 0);
    }).sort(function (a, b) {
      var o = { Hospital: 0, Imagem: 1, Lab: 2, Clinica: 3 };
      return (o[a.c] - o[b.c]) || (b._c - a._c) || a.n.localeCompare(b.n, 'pt');
    });
    $('#count').textContent = rows.length + (rows.length === 1 ? ' estabelecimento' : ' estabelecimentos');
    var html = rows.slice(0, ex.shown).map(function (d) {
      var on = inList(d.id);
      return '<article class="item"><div><h3>' + esc(d.n) + '</h3><div class="mt">' + esc(CATS[d.c] || d.c) +
        (d.b.length ? ' · ' + esc(d.b.join(', ')) : '') + (d.e ? ' · ' + esc(d.e) : '') + '</div></div>' +
        '<button type="button" class="tog" data-id="' + esc(d.id) + '" aria-pressed="' + on + '">' + (on ? '✓ Na lista' : '+ Minha lista') + '</button>' +
        '<div class="plans">' + OPS.map(function (o, i) {
          return '<span class="pl ' + (d.p[i] ? 'y' : 'n') + '">' + (d.p[i] ? '✓ ' : '') + esc(opName(o)) + '<span class="sr">' + (d.p[i] ? ' aceita' : ' não aceita') + '</span></span>';
        }).join('') + '</div></article>';
    }).join('');
    $('#list').innerHTML = html || '<div class="empty">Nenhum estabelecimento com esses filtros. Fale com um especialista: a rede completa das operadoras é maior que a nossa base.</div>';
    $$('.tog', root).forEach(function (b) { b.onclick = function () { toggle(b.dataset.id); }; });
    $('#more').hidden = rows.length <= ex.shown;
  }

  /* ---------- WhatsApp ---------- */
  var dlg = $('#lead');
  function buildMessage(f) {
    var L = [];
    L.push(window.RJ ? window.RJ.header : (CFG.mensagem || 'Olá! Quero uma cotação de plano de saúde.'));
    L.push('');
    if (f.nome) L.push('Nome: ' + f.nome);
    var tipo = f.tipo === 'empresa' ? 'Empresa / MEI' : f.tipo === 'familia' ? 'Minha família' : 'Para mim';
    L.push('Plano para: ' + tipo + (f.vidas ? ' · ' + f.vidas + (+f.vidas === 1 ? ' pessoa' : ' pessoas') : ''));
    if (f.cidade) L.push('Cidade: ' + f.cidade);
    if (window.RJ) { var rl = window.RJ.lines(); if (rl.length) { L.push(''); L = L.concat(rl); } }
    if (list.length) {
      L.push('');
      L.push('Quero na rede:');
      list.forEach(function (x) { L.push('• ' + itemName(x)); });
    }
    if (MODE === 'rede') {
      var bp = bestPlans();
      if (bp.length) {
        L.push('');
        L.push('Pelo comparador, os que mais atendem (' + bp[0].cov + ' de ' + bp[0].n + '): ' + bp.map(function (x) { return opName(x.o); }).join(', '));
      }
    }
    return L.join('\n');
  }
  function formData() {
    var fm = $('#lead-form');
    var cidadeSel = fm.elements.cidade_sel ? fm.elements.cidade_sel.value : '';
    var cidade = cidadeSel === '__outra' || !fm.elements.cidade_sel ? (fm.elements.cidade_txt ? fm.elements.cidade_txt.value.trim() : '') : cidadeSel;
    return {
      nome: fm.elements.nome.value.trim().slice(0, 80),
      tipo: (fm.querySelector('input[name=tipo]:checked') || {}).value || 'eu',
      vidas: fm.elements.vidas.value,
      cidade: cidade.slice(0, 80)
    };
  }
  function updatePreview() {
    var fm = $('#lead-form');
    var t = formData().tipo;
    var v = fm.elements.vidas;
    if (t === 'eu' && !v.dataset.touched) v.value = '1';
    if (t === 'familia' && !v.dataset.touched && v.value === '1') v.value = '3';
    if (t === 'empresa' && !v.dataset.touched && (v.value === '1' || v.value === '3')) v.value = '2';
    var out = fm.elements.cidade_txt;
    if (out && fm.elements.cidade_sel) out.parentNode.hidden = fm.elements.cidade_sel.value !== '__outra';
    $('#lead-preview').textContent = buildMessage(formData());
  }
  function openLead(src) {
    if (!dlg) return;
    if (window.RJ) window.RJ.prefill($('#lead-form'));
    updatePreview();
    if (typeof dlg.showModal === 'function') dlg.showModal(); else dlg.setAttribute('open', '');
    setTimeout(function () { $('#lead-form').elements.nome.focus(); }, 30);
    track('abrir_cotacao', src);
  }
  function setupLead() {
    if (!dlg) return;
    var fm = $('#lead-form');
    $$('[data-lead]').forEach(function (b) { b.addEventListener('click', function (e) { e.preventDefault(); openLead(b.dataset.lead); }); });
    $('#lead-x').onclick = function () { dlg.close(); };
    dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
    fm.addEventListener('input', function (e) { if (e.target.name === 'vidas') e.target.dataset.touched = '1'; updatePreview(); });
    fm.addEventListener('change', updatePreview);
    fm.addEventListener('submit', function (e) {
      e.preventDefault();
      var f = formData();
      var err = $('#lead-err');
      if (!f.vidas || +f.vidas < 1) { err.textContent = 'Informe quantas pessoas vão no plano.'; fm.elements.vidas.focus(); return; }
      err.textContent = '';
      var msg = buildMessage(f);
      track('enviar_whatsapp', f.tipo);
      if (CFG.whatsapp) {
        window.open('https://wa.me/' + CFG.whatsapp + '?text=' + encodeURIComponent(msg), '_blank', 'noopener');
        dlg.close();
      } else {
        // Número ainda não configurado em config/site.json: copia a mensagem para não perder o contato.
        if (navigator.clipboard) navigator.clipboard.writeText(msg).catch(function () {});
        err.textContent = 'O número de WhatsApp ainda não foi configurado no site. A mensagem foi copiada.';
      }
    });
  }

  function setupShare() {
    var b = $('#share');
    if (!b) return;
    b.onclick = function () {
      if (!list.length) { announce('Adicione itens à lista antes de compartilhar'); return; }
      var tok = list.map(function (x) { return x.id ? x.id : 't:' + x.t; }).join(',');
      var url = location.origin + location.pathname + '#lista=' + encodeURIComponent(tok);
      var done = function () { b.textContent = 'Link copiado ✓'; setTimeout(function () { b.textContent = 'Compartilhar lista'; }, 2200); };
      if (navigator.share) navigator.share({ title: document.title, url: url }).catch(function () {});
      else if (navigator.clipboard) navigator.clipboard.writeText(url).then(done, function () { prompt('Copie o link:', url); });
      else prompt('Copie o link:', url);
    };
    var c = $('#clear');
    if (c) c.onclick = function () { list = []; saveList(); renderAll(); announce('Lista limpa'); };
  }

  /* Métricas opcionais: se o site tiver Google Analytics (gtag) ou Meta Pixel (fbq), registra os eventos. */
  function track(ev, label) {
    try {
      if (window.gtag) window.gtag('event', ev, { event_label: label || '', cidade: CID ? CID.slug : 'hub' });
      if (window.fbq && ev === 'enviar_whatsapp') window.fbq('track', 'Lead');
    } catch (e) { /* sem métricas */ }
  }

  function renderAll() { renderSide(); renderQuick(); renderExplore(); }

  loadList();
  setupFinder();
  setupExplore();
  setupLead();
  setupShare();
  renderAll();
})();
