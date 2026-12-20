/* Raio-X do Reajuste: calculadora de impacto do reajuste anual de planos empresariais, MEI e por adesão.
   Lê a configuração de #cfg (campo "reajuste") e expõe window.RJ para o app.js montar a mensagem do WhatsApp. */
(function () {
  'use strict';
  var CFG = JSON.parse(document.getElementById('cfg').textContent);
  var R = CFG.reajuste || {};
  var OPS = (CFG.cidade && CFG.cidade.operadoras) || [];
  var CEN = R.cenarios || [10, 15, 20];
  var MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];
  var $ = function (s) { return document.querySelector(s); };
  var esc = function (s) {
    return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; });
  };
  var brl = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });
  var pct = function (x) { return String(Math.round(x * 100) / 100).replace('.', ',') + '%'; };
  var num = function (s) {
    s = String(s || '').replace(/[^\d,.-]/g, '');
    if (s.indexOf(',') >= 0) s = s.replace(/\./g, '').replace(',', '.');
    var n = parseFloat(s);
    return isFinite(n) ? n : NaN;
  };
  var KEY = 'reajuste:' + (CFG.cidade ? CFG.cidade.slug : '');

  var f = {
    op: $('#rj-op'), tipo: $('#rj-tipo'), vidas: $('#rj-vidas'), valor: $('#rj-valor'), mes: $('#rj-mes'), pct: $('#rj-pct')
  };
  f.op.innerHTML = '<option value="">Escolha a operadora</option>' +
    OPS.map(function (o) { return '<option value="' + esc(o.chave) + '">' + esc(o.marca) + '</option>'; }).join('') +
    '<option value="outra">Outra operadora</option>';
  f.mes.innerHTML = '<option value="">Escolha o mês</option>' + MESES.map(function (m, i) {
    return '<option value="' + i + '">' + m.charAt(0).toUpperCase() + m.slice(1) + '</option>';
  }).join('');

  try {
    var saved = JSON.parse(localStorage.getItem(KEY) || '{}');
    Object.keys(f).forEach(function (k) { if (saved[k] != null && f[k]) f[k].value = saved[k]; });
  } catch (e) { /* sem armazenamento local */ }

  function publicado(chave) {
    var v = R.operadoras && R.operadoras[chave];
    return typeof v === 'number' ? v : null;
  }
  function opNome(chave) {
    if (chave === 'outra') return 'Outra operadora';
    var o = OPS.filter(function (x) { return x.chave === chave; })[0];
    return o ? o.marca : '';
  }

  function read() {
    var vidas = parseInt(f.vidas.value, 10);
    var valor = num(f.valor.value);
    var p = num(f.pct.value);
    var pub = publicado(f.op.value);
    var fonte = 'informado';
    if (!(p > 0)) { p = null; if (pub != null) { p = pub; fonte = 'publicado'; } }
    return {
      op: f.op.value, tipo: f.tipo.value, vidas: vidas > 0 ? vidas : null, valor: valor > 0 ? valor : null,
      mes: f.mes.value === '' ? null : +f.mes.value, p: p, fonte: p == null ? null : fonte
    };
  }

  function janela(mes) {
    var hoje = new Date();
    var m = hoje.getMonth();
    var faltam = (mes - m + 12) % 12;
    return { faltam: faltam, de: MESES[(mes + 10) % 12], ate: MESES[(mes + 11) % 12] };
  }

  function card(lbl, val, sub, forte) {
    return '<div class="rj-k' + (forte ? ' rj-hot' : '') + '"><span>' + lbl + '</span><b>' + val + '</b>' + (sub ? '<small>' + sub + '</small>' : '') + '</div>';
  }

  function render() {
    var d = read();
    try { localStorage.setItem(KEY, JSON.stringify({ op: f.op.value, tipo: f.tipo.value, vidas: f.vidas.value, valor: f.valor.value, mes: f.mes.value, pct: f.pct.value })); } catch (e) { /* ok */ }
    var out = $('#rj-out');
    var pubHint = $('#rj-pub');
    var pub = publicado(d.op);
    pubHint.textContent = pub != null && !(num(f.pct.value) > 0)
      ? 'Usando o índice divulgado pela ' + opNome(d.op) + ' para contratos com menos de 30 pessoas (' + pct(pub) + (R.ciclo ? ', ciclo ' + R.ciclo : '') + '). Se a sua carta trouxer outro número, digite acima.'
      : 'Está na carta ou no e-mail de reajuste da operadora. Não tem ainda? Deixe em branco e veja os cenários.';

    if (!d.valor) {
      out.innerHTML = '<div class="rj-empty">Preencha a <b>mensalidade total</b> do plano para ver o impacto do reajuste.</div>';
      return;
    }
    var html = '';
    if (d.p != null) {
      var novo = d.valor * (1 + d.p / 100), mais = novo - d.valor;
      html += '<p class="rj-cap">' + (d.fonte === 'publicado' ? 'Índice divulgado pela operadora: ' : 'Com reajuste de ') + '<b>' + pct(d.p) + '</b></p>';
      html += '<div class="rj-grid">' +
        card('Nova mensalidade', brl.format(novo), 'hoje ' + brl.format(d.valor)) +
        card('A mais por mês', '+ ' + brl.format(mais), '') +
        card('A mais em 12 meses', '+ ' + brl.format(mais * 12), 'até o próximo reajuste', true) +
        (d.vidas ? card('Por pessoa', brl.format(novo / d.vidas), 'hoje ' + brl.format(d.valor / d.vidas)) : '') +
        '</div>';
    } else {
      var mx = d.valor * (CEN[CEN.length - 1] / 100) * 12;
      html += '<p class="rj-cap">Sem o índice da sua operadora, veja <b>' + CEN.length + ' cenários</b>. São simulações, não o reajuste do seu contrato.</p>';
      html += '<div class="rj-sc">' + CEN.map(function (c) {
        var mais = d.valor * c / 100;
        return '<div class="rj-row"><div class="rj-top"><b>' + pct(c) + '</b><span>' + brl.format(d.valor + mais) + '/mês</span></div>' +
          '<div class="rk-bar"><b style="width:' + (100 * mais * 12 / mx) + '%;background:var(--gold)"></b></div>' +
          '<small>+ ' + brl.format(mais) + ' por mês · <strong>+ ' + brl.format(mais * 12) + ' em 12 meses</strong></small></div>';
      }).join('') + '</div>';
    }
    if (d.mes != null) {
      var j = janela(d.mes);
      html += '<div class="rj-when"><b>' + (j.faltam === 0 ? 'O reajuste é este mês.' : 'Faltam ' + j.faltam + (j.faltam === 1 ? ' mês' : ' meses') + ' para o reajuste de ' + MESES[d.mes] + '.') + '</b> ' +
        (j.faltam === 0 ? 'Ainda dá para comparar alternativas para os próximos meses.' : j.faltam <= 2 ? 'Você está na janela ideal para comparar alternativas.' :
          'A janela ideal para comparar é de ' + j.de + ' a ' + j.ate + ', entre 60 e 30 dias antes.') + '</div>';
    }
    var notas = [];
    if (d.vidas && d.vidas < 30 && d.tipo === 'empresarial') notas.push('Com menos de 30 pessoas, o contrato entra no agrupamento (pool) da operadora: todos os contratos do grupo recebem o mesmo índice, que a operadora precisa divulgar.');
    notas.push('Além do reajuste anual, quem muda de faixa etária no ano tem um aumento próprio, que soma a este.');
    html += '<ul class="rj-notes">' + notas.map(function (n) { return '<li>' + n + '</li>'; }).join('') + '</ul>';
    out.innerHTML = html;
  }

  Object.keys(f).forEach(function (k) { f[k].addEventListener('input', render); f[k].addEventListener('change', render); });
  render();

  window.RJ = {
    header: 'Olá! Fiz o Raio-X do Reajuste e quero ver alternativas antes do reajuste.',
    prefill: function (form) {
      var d = read();
      var emp = form.querySelector('input[name=tipo][value=empresa]');
      if (emp) emp.checked = true;
      if (d.vidas) { form.elements.vidas.value = d.vidas; form.elements.vidas.dataset.touched = '1'; }
    },
    lines: function () {
      var d = read(), L = [];
      if (d.op) L.push('Operadora atual: ' + opNome(d.op) + (d.tipo === 'adesao' ? ' (por adesão)' : ' (empresarial)'));
      if (d.valor) L.push('Mensalidade atual: ' + brl.format(d.valor));
      if (d.mes != null) L.push('Aniversário do contrato: ' + MESES[d.mes]);
      if (d.valor && d.p != null) {
        var novo = d.valor * (1 + d.p / 100);
        L.push('Reajuste ' + (d.fonte === 'publicado' ? 'divulgado' : 'informado') + ': ' + pct(d.p) + ' → ' + brl.format(novo) + '/mês (+ ' + brl.format((novo - d.valor) * 12) + ' em 12 meses)');
      } else if (d.valor) {
        L.push('Ainda não sei o índice do reajuste.');
      }
      return L;
    }
  };
})();
