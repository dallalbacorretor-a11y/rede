#!/usr/bin/env python3
"""Gera o site público (pasta publico/) a partir de config/site.json e das planilhas em dados/.

Uso:  python3 scripts/gerar_site.py

Para adicionar a rede de uma cidade:
  1. Copie dados/modelo.csv para dados/<cidade>.csv e preencha (Excel ou Google Sheets, separador ;).
  2. Em config/site.json, na cidade, preencha "dados" com o caminho do CSV e a lista de "operadoras"
     (a "chave" de cada operadora é o nome da coluna dela no CSV).
  3. Rode este script e publique.
"""
import csv
import html
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "publico"
CATEGORIAS = {"hospital": "Hospital", "clinica": "Clinica", "clínica": "Clinica", "lab": "Lab",
              "laboratorio": "Lab", "laboratório": "Lab", "imagem": "Imagem", "diagnostico": "Imagem"}
SIM = {"1", "x", "sim", "s", "yes", "true", "✓"}
avisos = []


def e(s):
    return html.escape(str(s), quote=True)


def slug(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def ler_rede(cidade):
    caminho = RAIZ / cidade["dados"]
    texto = caminho.read_text(encoding="utf-8-sig")
    sep = ";" if texto.split("\n", 1)[0].count(";") >= texto.split("\n", 1)[0].count(",") else ","
    linhas = list(csv.DictReader(texto.splitlines(), delimiter=sep))
    chaves = [o["chave"] for o in cidade["operadoras"]]
    faltando = [c for c in chaves if linhas and c not in linhas[0]]
    if faltando:
        sys.exit(f"ERRO: {caminho.name} não tem as colunas {faltando} (definidas em config/site.json)")
    rede, ids, brancos = [], set(), 0
    for n, r in enumerate(linhas, start=2):
        nome = (r.get("nome") or "").strip()
        if not nome:
            continue
        cat = CATEGORIAS.get((r.get("categoria") or "").strip().lower())
        if not cat:
            avisos.append(f"{caminho.name} linha {n}: categoria '{r.get('categoria')}' inválida, usei Clínica")
            cat = "Clinica"
        base, i = slug(nome) or "item", 2
        pid = base
        while pid in ids:
            pid, i = f"{base}-{i}", i + 1
        ids.add(pid)
        rede.append({
            "id": pid, "n": nome, "c": cat,
            "b": [b.strip() for b in (r.get("bairros") or "").split("|") if b.strip()],
            "e": (r.get("especialidades") or "").strip(),
            "p": [1 if (r.get(c) or "").strip().lower() in SIM else 0 for c in chaves],
        })
        brancos += sum(1 for c in chaves if not (r.get(c) or "").strip())
    cidade["_brancos"] = brancos
    return rede


def json_script(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


ICON_WA = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 '
           '10 0 1 0 12 2Zm0 18.2c-1.5 0-3-.4-4.3-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 '
           '1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.9c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 '
           '2.2c0 1.3.9 2.5 1.1 2.7.1.2 1.8 2.8 4.4 3.9 1.6.7 2.3.8 3.1.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.2-1.2-.1-.1-.3-.2-.5-.3Z"/></svg>')
ICON_LUPA = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true">'
             '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>')


def pagina(cfg, *, titulo, descricao, caminho, modo, corpo, dados_js, cidade_atual=None, extra_head="", scripts=(), atual=""):
    pre = "../" * caminho.count("/")
    canon = ""
    if cfg.get("dominio"):
        canon = f'<link rel="canonical" href="{e(cfg["dominio"].rstrip("/") + "/" + caminho)}">'
    nav = "".join(
        f'<a class="city" href="{pre}{c["slug"]}/"{" aria-current=page" if caminho == c["slug"] + "/" else ""}>{e(c["nome"])}</a>'
        for c in cfg["cidades"])
    nav += "".join(
        f'<a class="city" href="{pre}{c["slug"]}/reajuste/"{" aria-current=page" if caminho == c["slug"] + "/reajuste/" else ""}>'
        f'{"Raio-X do Reajuste" if len(cfg["cidades"]) == 1 else "Reajuste " + e(c["nome"])}</a>'
        for c in cfg["cidades"] if (c.get("reajuste") or {}).get("ativo"))
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descricao)}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descricao)}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#f6f5f1">
{canon}
<link rel="stylesheet" href="{pre}assets/app.css">
{extra_head}
</head>
<body data-mode="{modo}">
<header class="top"><div class="wrap">
  <a class="brand" href="{pre or './'}">{e(cfg["marca"])}<small>{"Comparador de rede credenciada" if cfg["_tem_marca"] else "Planos de saúde · PR, SC e Brasil"}</small></a>
  <nav class="nav" aria-label="Cidades">{nav}
    <a class="btn btn-wa btn-sm" href="#" data-lead="topo">{ICON_WA}<span>Cotação</span></a></nav>
</div></header>
<main>
{corpo}
</main>
{rodape(cfg, pre, cidade_atual)}
<div class="mbar"><div class="info" id="mbar-info"><b>Cotação sem compromisso</b>Fale com um especialista no WhatsApp</div>
  <a class="btn btn-wa" href="#" data-lead="barra">{ICON_WA}WhatsApp</a></div>
{modal(cfg, cidade_atual, pre)}
<div class="sr" aria-live="polite" id="live"></div>
<script type="application/json" id="cfg">{json_script(dados_js)}</script>
{"".join(f'<script src="{pre}assets/{s}" defer></script>' for s in scripts)}
<script src="{pre}assets/app.js" defer></script>
</body>
</html>
"""


def rodape(cfg, pre, cidade):
    legal = " · ".join(x for x in [
        f"Registro SUSEP {e(cfg['registro_susep'])}" if cfg.get("registro_susep") else "",
        f"CNPJ {e(cfg['cnpj'])}" if cfg.get("cnpj") else "",
        f'<a href="mailto:{e(cfg["email"])}">{e(cfg["email"])}</a>' if cfg.get("email") else "",
        f'<a href="https://instagram.com/{e(cfg["instagram"].lstrip("@"))}" rel="noopener">Instagram</a>' if cfg.get("instagram") else "",
    ] if x)
    fontes = f"<div>Fontes da rede ({e(cidade['nome'])}): {e(cidade['fontes'])}. Somente estabelecimentos.</div>" if cidade and cidade.get("fontes") else ""
    return f"""<footer class="foot"><div class="wrap">
  <b>{e(cfg["marca"])}</b>
  <div>{e(cfg.get("slogan", ""))}</div>
  {f"<div>{legal}</div>" if legal else ""}
  {fontes}
  <div>A rede credenciada muda com frequência e varia por produto, acomodação e região. Este comparador é uma referência e não substitui a consulta ao
  portal oficial da operadora; confirmamos a rede antes de qualquer contratação. Marcas citadas pertencem às respectivas operadoras.</div>
  <div><a href="{pre}privacidade/">Privacidade</a> · Atualizado em {date.today().strftime("%d/%m/%Y")}</div>
</div></footer>"""


def modal(cfg, cidade, pre):
    if cidade:
        ops = "".join(f"<option>{e(m)}</option>" for m in cidade["municipios"])
        campo_cidade = f"""<div class="f"><label for="l-cid">Cidade</label>
      <select id="l-cid" name="cidade_sel">{ops}<option value="__outra">Outra cidade</option></select></div>
    <div class="f" hidden><label for="l-cid2">Qual cidade?</label><input id="l-cid2" name="cidade_txt" autocomplete="address-level2" maxlength="80"></div>"""
    else:
        campo_cidade = """<div class="f"><label for="l-cid2">Sua cidade</label>
      <input id="l-cid2" name="cidade_txt" autocomplete="address-level2" maxlength="80" placeholder="Ex.: Ponta Grossa – PR"></div>"""
    return f"""<dialog id="lead" aria-labelledby="lead-t">
  <div class="mh"><div><h2 id="lead-t">Receber cotação no WhatsApp</h2>
    <p>Um especialista confere a rede e te responde com as opções.</p></div>
    <button class="x" id="lead-x" type="button" aria-label="Fechar">×</button></div>
  <form class="lead" id="lead-form" novalidate>
    <div class="f"><label for="l-nome">Seu nome</label><input id="l-nome" name="nome" autocomplete="name" maxlength="80"></div>
    <fieldset class="f"><legend>O plano é para</legend><div class="seg">
      <label><input type="radio" name="tipo" value="eu" checked><span>Mim</span></label>
      <label><input type="radio" name="tipo" value="familia"><span>Minha família</span></label>
      <label><input type="radio" name="tipo" value="empresa"><span>Empresa / MEI</span></label>
    </div></fieldset>
    <div class="row2">
      <div class="f"><label for="l-vidas">Quantas pessoas?</label><input id="l-vidas" name="vidas" type="number" min="1" max="999" inputmode="numeric" value="1"></div>
      {campo_cidade}
    </div>
    <div class="f"><label>Mensagem que será enviada</label><div class="preview" id="lead-preview"></div></div>
    <div class="err" id="lead-err" role="alert"></div>
    <button class="btn btn-wa" type="submit">{ICON_WA}Abrir WhatsApp</button>
    <p class="lgpd">Nada é gravado neste site: a mensagem só é enviada se você tocar em enviar no WhatsApp.
      Seus dados são usados apenas para a cotação. <a href="{pre}privacidade/">Privacidade</a>.</p>
  </form>
</dialog>"""


def json_ld(cfg, area):
    if not cfg["_tem_marca"]:
        return ""
    d = {"@context": "https://schema.org", "@type": "InsuranceAgency", "name": cfg["marca"],
         "areaServed": area, "description": cfg.get("slogan", "")}
    if cfg.get("dominio"):
        d["url"] = cfg["dominio"]
    return f'<script type="application/ld+json">{json_script(d)}</script>'


def lado(cidade, com_rede):
    rank = ("""<div class="rank"><h3 id="rank-h" style="font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:10px 0 0"></h3>"""
            """<div id="rank" aria-live="polite"></div></div>""") if com_rede else ""
    sub = ("Adicione hospitais, clínicas e laboratórios. Mostramos quais planos atendem cada um."
           if com_rede else "Adicione os hospitais, clínicas e laboratórios que você não abre mão. O especialista compara a rede para você.")
    return f"""<aside class="panel side" aria-labelledby="side-t">
  <div class="side-h"><h2 id="side-t">Sua lista <small style="font-family:var(--sans);font-size:13px;color:var(--muted)" id="side-count"></small></h2>
    <p>{sub}</p></div>
  <div class="mylist" id="mylist" data-empty="Nenhum item ainda. Use a busca acima."></div>
  {rank}
  <div class="side-cta">
    <a class="btn btn-wa" href="#" data-lead="lista">{ICON_WA}Receber cotação no WhatsApp</a>
    <div style="display:flex;gap:8px"><button type="button" class="btn btn-ghost btn-sm" id="share" style="flex:1">Compartilhar lista</button>
      <button type="button" class="btn btn-ghost btn-sm" id="clear">Limpar</button></div>
    <p class="note">Cotação sem compromisso, com a rede confirmada pela operadora.</p>
  </div>
</aside>"""


def passos(com_rede):
    p2 = ("Veja na hora quais planos atendem tudo e o que fica de fora."
          if com_rede else "Um especialista cruza sua lista com a rede de cada operadora.")
    return f"""<section class="sec"><div class="wrap">
  <h2>Como funciona</h2><p class="sec-sub">Plano bom é o que tem o seu hospital. Comece pela rede, depois pelo preço.</p>
  <div class="steps">
    <div class="step"><b>1</b><h3>Monte sua lista</h3><p>Hospitais, clínicas, laboratórios e centros de imagem que você e sua família usam.</p></div>
    <div class="step"><b>2</b><h3>Compare a rede</h3><p>{p2}</p></div>
    <div class="step"><b>3</b><h3>Receba a cotação</h3><p>No WhatsApp, com valores para pessoa física, família, MEI ou empresa e a rede confirmada.</p></div>
  </div></div></section>"""


def faq(cidade, rede, ops):
    itens = [
        ("A rede deste site é oficial?", "Ela é montada a partir das redes divulgadas pelas operadoras, mas a rede muda com frequência e varia por produto. "
         "Antes de qualquer contratação, confirmamos cada hospital e laboratório da sua lista no portal oficial."),
        ("Vocês fazem plano para MEI e pequenas empresas?", "Sim. Planos empresariais podem ser contratados a partir de 2 pessoas, inclusive com CNPJ de MEI, "
         "e costumam ter valores menores que os planos individuais."),
        (f"Vocês atendem fora de {cidade['nome']}?", "Sim. Nosso foco é Curitiba e região, Joinville, Florianópolis e Santa Catarina, mas fazemos cotações para todo o Brasil."),
    ]
    html_itens = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in itens)
    tabela = ""
    hosp = [d for d in rede if d["c"] == "Hospital"]
    if hosp and ops:
        linhas = "".join(
            f"<tr><td>{e(d['n'])}</td><td>{e(', '.join(o['marca'] + (' ' + o['produto'] if o['produto'] else '') for o, p in zip(ops, d['p']) if p) or 'nenhum dos planos comparados')}</td></tr>"
            for d in sorted(hosp, key=lambda d: d["n"]))
        tabela = (f"<details><summary>Hospitais de {e(cidade['nome'])} e os planos que aceitam</summary>"
                  f"<table class='seo-table'><thead><tr><th>Hospital</th><th>Planos comparados que aceitam</th></tr></thead><tbody>{linhas}</tbody></table></details>")
    return f"""<section class="sec"><div class="wrap" style="max-width:820px">
  <h2>Perguntas frequentes</h2>{tabela}{html_itens}</div></section>"""


def pagina_cidade(cfg, cidade):
    com_rede = bool(cidade.get("dados"))
    rede = ler_rede(cidade) if com_rede else []
    if com_rede and not rede:
        sys.exit(f"ERRO: {cidade['dados']} está vazio")
    sugestoes = []
    if com_rede and cidade["_brancos"]:
        avisos.append(f"{cidade['nome']}: {cidade['_brancos']} células de plano em branco em {cidade['dados']}. "
                      "A página fica no modo especialista até a planilha estar completa (use 1 = aceita, 0 = não aceita).")
        sugestoes = [d["n"] for d in rede]
        com_rede, rede = False, []
    nome, regiao = cidade["nome"], cidade["regiao"]
    n_hosp = sum(1 for d in rede if d["c"] == "Hospital")
    if com_rede:
        h1 = f"Qual plano de saúde atende <em>os hospitais que você usa</em> em {e(nome)}?"
        lead = (f"Compare a rede de {len(cidade['operadoras'])} planos em {len(rede)} estabelecimentos de {e(regiao)}, incluindo {n_hosp} hospitais. "
                "Monte sua lista e veja na hora qual plano atende tudo.")
        label = "Busque um hospital, clínica ou laboratório"
        ph = "Ex.: Hospital Dona Helena, laboratório, pediatria…" if nome == "Joinville" else "Ex.: nome do hospital, laboratório, especialidade…"
        aviso = ""
        explorar = f"""<section class="sec" id="explore"><div class="wrap">
  <h2>Explore a rede de {e(nome)}</h2><p class="sec-sub">Filtre por categoria, bairro ou plano. Toque em “Minha lista” para comparar.</p>
  <div class="filters">
    <label class="sr" for="f-q">Filtrar por nome</label>
    <div class="search" style="flex:1;min-width:200px">{ICON_LUPA}<input id="f-q" type="search" placeholder="Filtrar por nome ou especialidade" style="padding:9px 12px 9px 40px;font-size:14px;box-shadow:none;border-radius:10px"></div>
    <label class="sr" for="f-cat">Categoria</label><select id="f-cat"></select>
    <label class="sr" for="f-bairro">Bairro</label><select id="f-bairro"></select>
    <label class="sr" for="f-op">Plano</label><select id="f-op"></select>
  </div>
  <p class="count" id="count" aria-live="polite"></p>
  <div class="list" id="list"></div>
  <button type="button" class="btn btn-ghost more" id="more">Mostrar mais</button>
</div></section>"""
    else:
        h1 = f"Plano de saúde em {e(nome)}: <em>com os hospitais que você usa</em>"
        lead = (f"Diga quais hospitais, clínicas e laboratórios de {e(regiao)} não podem faltar. "
                "Um especialista compara a rede de cada operadora e te manda as opções no WhatsApp.")
        label = "Quais hospitais, clínicas ou laboratórios você não abre mão?"
        ph = "Digite o nome e toque Enter"
        aviso = f"""<p class="notice">O comparador automático de {e(nome)} está em atualização. Enquanto isso, a comparação é feita por um especialista, sem custo.</p>"""
        explorar = ""
        if not sugestoes:
            avisos.append(f"{nome}: sem planilha de rede, página no modo consultoria (lista livre + WhatsApp)")

    muni = "".join(f"<span>{e(m)}</span>" for m in cidade["municipios"])
    corpo = f"""<section class="hero"><div class="wrap">
  <div class="eyebrow">Comparador de rede · {e(regiao)}</div>
  <h1>{h1}</h1>
  <p class="lead">{lead}</p>
  <div class="finder">
    <label for="q">{label}</label>
    <div class="search">{ICON_LUPA}<input id="q" type="search" autocomplete="off" placeholder="{e(ph)}" role="combobox" aria-expanded="false" aria-controls="suggest" aria-autocomplete="list"></div>
    <div class="suggest" id="suggest" role="listbox" hidden></div>
    <div class="quick" id="quick"></div>
  </div>
  {aviso}
</div></section>
<section class="sec" style="padding-top:6px"><div class="wrap">
  <div class="cmp">
    <div>
      {'' if com_rede else '<div class="panel" style="padding:20px"><h2>Atendemos ' + e(regiao) + '</h2><p class="sec-sub" style="margin-bottom:6px">Cotação para pessoa física, família, MEI e empresas.</p><div class="chips-mun">' + muni + '</div></div>'}
      {'<div class="panel" style="padding:20px"><h2 style="font-size:21px">Por que começar pela rede?</h2><p class="sec-sub" style="margin:0">Dois planos com preço parecido podem ter redes muito diferentes. Quem descobre isso na hora de usar já está doente. Aqui você descobre antes.</p></div>' if com_rede else ''}
      {('<a class="panel" href="reajuste/" style="display:block;padding:20px;margin-top:16px;text-decoration:none;color:inherit;border:2px solid var(--gold)">'
        '<div class="eyebrow">Empresas e MEI</div><h2 style="font-size:21px;margin-top:6px">O reajuste do seu plano está chegando?</h2>'
        '<p class="sec-sub" style="margin:0 0 8px">Calcule em um minuto quanto ele custa em 12 meses e quando é a hora de comparar.</p>'
        '<span style="font-weight:700;color:var(--accent)">Fazer o Raio-X do Reajuste →</span></a>') if (cidade.get("reajuste") or {}).get("ativo") else ''}
    </div>
    {lado(cidade, com_rede)}
  </div>
</div></section>
{explorar}
{passos(com_rede)}
{faq(cidade, rede, cidade["operadoras"])}"""

    if com_rede:
        titulo = f"Plano de saúde em {nome}: compare a rede credenciada | {cfg['marca']}"
        desc = (f"Descubra qual plano de saúde atende os hospitais, clínicas e laboratórios que você usa em {nome}. "
                f"Compare {len(cidade['operadoras'])} planos em {len(rede)} estabelecimentos e receba cotação no WhatsApp.")
    else:
        titulo = f"Plano de saúde em {nome} e região: cotação pela rede que você usa | {cfg['marca']}"
        desc = (f"Plano de saúde em {regiao} para você, sua família, MEI ou empresa. Diga quais hospitais você usa "
                "e receba a comparação de rede e a cotação no WhatsApp.")
    dados_js = {"whatsapp": cfg["whatsapp"], "mensagem": cfg.get("mensagem_padrao"),
                "cidade": {k: cidade[k] for k in ("slug", "nome", "regiao", "municipios", "operadoras")}, "rede": rede,
                "sugestoes": sugestoes}
    area = [{"@type": "City", "name": m} for m in cidade["municipios"]]
    return pagina(cfg, titulo=titulo, descricao=desc, caminho=f"{cidade['slug']}/", modo="rede" if com_rede else "consultoria",
                  corpo=corpo, dados_js=dados_js, cidade_atual=cidade, extra_head=json_ld(cfg, area))


MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


def pagina_reajuste(cfg, cidade):
    rj = cidade["reajuste"]
    nome, regiao = cidade["nome"], cidade["regiao"]
    pub = {k: v for k, v in (rj.get("operadoras") or {}).items() if isinstance(v, (int, float))}
    if not pub:
        avisos.append(f"Reajuste {nome}: nenhum índice de operadora em config/site.json; a página usa o índice digitado pelo cliente ou cenários")
    tabela = ""
    if pub:
        linhas = "".join(f"<tr><td>{e(o['marca'])}</td><td>{str(pub[o['chave']]).replace('.', ',')}%</td></tr>"
                         for o in cidade["operadoras"] if o["chave"] in pub)
        tabela = (f"<details><summary>Índices divulgados pelas operadoras{(' · ciclo ' + e(rj['ciclo'])) if rj.get('ciclo') else ''}</summary>"
                  f"<table class='seo-table'><thead><tr><th>Operadora</th><th>Contratos com menos de 30 pessoas</th></tr></thead><tbody>{linhas}</tbody></table>"
                  f"<p>{('Fonte: ' + e(rj['fonte']) + '. ') if rj.get('fonte') else ''}Confirme sempre na carta de reajuste do seu contrato.</p></details>")
    faq_itens = [
        ("Quando o plano empresarial é reajustado?", "Uma vez por ano, no mês de aniversário do contrato, que é o mês em que ele começou. "
         "Quem muda de faixa etária também tem um aumento próprio, previsto no contrato."),
        ("Como é definido o reajuste de empresas pequenas?", "Contratos com menos de 30 pessoas entram num agrupamento (pool) da operadora. "
         "Todos os contratos do grupo recebem o mesmo índice, que a operadora precisa divulgar."),
        ("Vale a pena trocar de plano antes do reajuste?", "Depende da rede e do preço das alternativas para a sua empresa. "
         "O ideal é comparar entre 60 e 30 dias antes do aniversário, conferindo hospitais, carências e valores por faixa etária."),
        ("MEI pode ter plano empresarial?", "Sim. Planos empresariais podem ser contratados com CNPJ de MEI, normalmente a partir de 2 pessoas."),
    ]
    faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq_itens)
    corpo = f"""<section class="hero" style="padding-bottom:10px"><div class="wrap">
  <div class="eyebrow">Raio-X do Reajuste · Empresas e MEI · {e(regiao)}</div>
  <h1>Quanto o reajuste do plano vai <em>custar para a sua empresa</em>?</h1>
  <p class="lead">Em um minuto, veja quanto a mensalidade sobe, quanto isso pesa em 12 meses e quando é a hora de comparar alternativas.</p>
</div></section>
<section class="sec" style="padding-top:14px"><div class="wrap"><div class="rj">
  <form class="panel rj-form" id="rj-form" onsubmit="return false" aria-labelledby="rj-ft">
    <h2 id="rj-ft" style="font-size:21px;margin:0">Seu plano hoje</h2>
    <div class="row2">
      <div class="f"><label for="rj-op">Operadora atual</label><select id="rj-op"></select></div>
      <div class="f"><label for="rj-tipo">Tipo de contrato</label><select id="rj-tipo">
        <option value="empresarial">Empresarial / MEI</option><option value="adesao">Por adesão</option></select></div>
    </div>
    <div class="row2">
      <div class="f"><label for="rj-vidas">Pessoas no plano</label><input id="rj-vidas" type="number" min="1" max="9999" inputmode="numeric" placeholder="Ex.: 6"></div>
      <div class="f"><label for="rj-valor">Mensalidade total (R$)</label><input id="rj-valor" inputmode="decimal" placeholder="Ex.: 3.800,00" autocomplete="off"></div>
    </div>
    <div class="f"><label for="rj-mes">Mês de aniversário do contrato</label><select id="rj-mes"></select>
      <div class="hint">É o mês em que o contrato começou. O reajuste anual vem nesse mês.</div></div>
    <div class="f"><label for="rj-pct">Reajuste anunciado (%) <span style="font-weight:500;color:var(--muted)">opcional</span></label>
      <input id="rj-pct" inputmode="decimal" placeholder="Ex.: 18,5" autocomplete="off">
      <div class="hint" id="rj-pub"></div></div>
  </form>
  <div class="panel rj-res" aria-live="polite">
    <h2>O impacto no seu caixa</h2>
    <div id="rj-out"></div>
    <div class="rj-cta">
      <a class="btn btn-wa" href="#" data-lead="reajuste">{ICON_WA}Quero alternativas antes do reajuste</a>
      <p class="note" style="font-size:12px;color:var(--muted);text-align:center;margin:0">Comparamos rede, carências e valores. Sem compromisso.</p>
    </div>
  </div>
</div></div></section>
<section class="sec"><div class="wrap">
  <h2>Como funciona</h2><p class="sec-sub">Reajuste não é surpresa: ele tem data marcada. Quem compara antes negocia melhor.</p>
  <div class="steps">
    <div class="step"><b>1</b><h3>Faça o Raio-X</h3><p>Veja quanto o reajuste custa por mês e em 12 meses, e quanto falta para ele chegar.</p></div>
    <div class="step"><b>2</b><h3>Compare antes da data</h3><p>Um especialista levanta alternativas com a rede que sua equipe usa, entre 60 e 30 dias antes do aniversário.</p></div>
    <div class="step"><b>3</b><h3>Decida com números</h3><p>Ficar, trocar de produto ou trocar de operadora: você decide vendo rede, carências e preço lado a lado.</p></div>
  </div></div></section>
<section class="sec"><div class="wrap" style="max-width:820px"><h2>Perguntas frequentes</h2>{tabela}{faq_html}</div></section>"""
    dados_js = {"whatsapp": cfg["whatsapp"], "mensagem": cfg.get("mensagem_padrao"),
                "cidade": {k: cidade[k] for k in ("slug", "nome", "regiao", "municipios", "operadoras")}, "rede": [],
                "reajuste": {"operadoras": pub, "ciclo": rj.get("ciclo", ""), "cenarios": rj.get("cenarios") or [10, 15, 20]}}
    return pagina(cfg, titulo=f"Reajuste do plano de saúde empresarial em {nome}: calcule o impacto" + (f" | {cfg['marca']}" if cfg["_tem_marca"] else ""),
                  descricao=f"Calcule quanto o reajuste do plano de saúde da sua empresa ou MEI vai custar por mês e em 12 meses, e receba alternativas em {regiao}.",
                  caminho=f"{cidade['slug']}/reajuste/", modo="reajuste", corpo=corpo, dados_js=dados_js, cidade_atual=cidade,
                  scripts=("reajuste.js",))


def pagina_hub(cfg):
    cards = []
    for c in sorted(cfg["cidades"], key=lambda c: not c.get("destaque")):
        if c.get("dados"):
            n = sum(1 for _ in csv.reader((RAIZ / c["dados"]).read_text(encoding="utf-8-sig").splitlines())) - 1
            k, p = "Comparador online", f"{len(c['operadoras'])} planos · {n} estabelecimentos. Monte sua lista e veja qual plano atende tudo."
        else:
            k, p = "Comparação com especialista", "Diga quais hospitais você usa e receba a comparação de rede e a cotação no WhatsApp."
        if c.get("destaque"):
            k = "Atendimento prioritário · " + k
        cards.append(f"""<a class="cc{' feat' if c.get('destaque') else ''}" href="{c['slug']}/">
  <span class="k">{e(k)}</span><h3>{e(c['regiao'])}</h3><p>{e(p)}</p><span class="go">Abrir {e(c['nome'])} →</span></a>""")
    outras = " · ".join(cfg.get("outras_regioes", []))
    cards.append(f"""<button type="button" class="cc" data-lead="outras">
  <span class="k">Outras cidades</span><h3>Paraná, Santa Catarina e Brasil</h3><p>{e(outras)}. Fazemos a cotação e conferimos a rede da sua cidade.</p>
  <span class="go">Pedir cotação →</span></button>""")
    corpo = f"""<section class="hero"><div class="wrap">
  <div class="eyebrow">Comparador de rede credenciada</div>
  <h1>Escolha o plano de saúde <em>pela rede que você usa</em>, não só pelo preço.</h1>
  <p class="lead">Descubra quais planos atendem os hospitais, clínicas e laboratórios da sua família ou da sua empresa,
  e receba a cotação no WhatsApp com a rede confirmada.</p>
</div></section>
<section class="sec" style="padding-top:0"><div class="wrap">
  <h2>Escolha sua região</h2><p class="sec-sub">Foco em Curitiba e região, Joinville, Florianópolis e Santa Catarina. Atendemos todo o Brasil.</p>
  <div class="cities">{''.join(cards)}</div>
</div></section>
{passos(True)}"""
    area = [{"@type": "State", "name": "Paraná"}, {"@type": "State", "name": "Santa Catarina"}, {"@type": "Country", "name": "Brasil"}]
    return pagina(cfg, titulo="Comparador de rede de planos de saúde · Curitiba, Joinville e Florianópolis" + (f" | {cfg['marca']}" if cfg["_tem_marca"] else ""),
                  descricao="Compare a rede credenciada dos planos de saúde antes de contratar. Curitiba e região, Joinville, Florianópolis, Paraná, Santa Catarina e todo o Brasil.",
                  caminho="", modo="hub", corpo=corpo,
                  dados_js={"whatsapp": cfg["whatsapp"], "mensagem": cfg.get("mensagem_padrao"), "cidade": None, "rede": []},
                  extra_head=json_ld(cfg, area))


def pagina_privacidade(cfg):
    corpo = f"""<section class="hero"><div class="wrap" style="max-width:760px">
  <div class="eyebrow">Privacidade</div><h1>Como tratamos seus dados</h1>
  <div class="lead" style="font-size:16px">
  <p>Este site não tem cadastro e não grava seus dados em servidor. A lista de hospitais que você monta fica salva apenas no seu próprio navegador
  (armazenamento local), para você não perdê-la ao voltar.</p>
  <p>Quando você toca em “Abrir WhatsApp”, o site monta uma mensagem com o que você preencheu. Ela só é enviada se você confirmar o envio no WhatsApp.
  A partir daí, usamos as informações apenas para fazer a sua cotação, conforme a Lei Geral de Proteção de Dados (LGPD).</p>
  <p>Não pedimos informações sobre doenças ou tratamentos neste site. Se a cotação exigir alguma informação de saúde, ela é tratada com sigilo e
  usada apenas para a proposta junto à operadora.</p>
  <p>Para pedir a exclusão dos seus dados, fale conosco pelo mesmo WhatsApp{(' ou pelo e-mail ' + e(cfg['email'])) if cfg.get('email') else ''}.</p>
  </div></div></section>"""
    return pagina(cfg, titulo=f"Privacidade | {cfg['marca']}", descricao="Como o comparador de rede trata seus dados.",
                  caminho="privacidade/", modo="hub", corpo=corpo,
                  dados_js={"whatsapp": cfg["whatsapp"], "mensagem": cfg.get("mensagem_padrao"), "cidade": None, "rede": []})


def main():
    cfg = json.loads((RAIZ / "config" / "site.json").read_text(encoding="utf-8"))
    tem_marca = bool((cfg.get("marca") or "").strip())
    cfg["marca"] = cfg["marca"].strip() if tem_marca else "Comparador de Rede"
    cfg["_tem_marca"] = tem_marca
    cfg["whatsapp"] = re.sub(r"\D", "", cfg.get("whatsapp") or "")
    if cfg["whatsapp"] and not cfg["whatsapp"].startswith("55"):
        cfg["whatsapp"] = "55" + cfg["whatsapp"]
    if not cfg["whatsapp"]:
        avisos.append("WhatsApp NÃO configurado em config/site.json: o botão só copia a mensagem. Preencha antes de divulgar.")
    cfg["cidades"] = [c for c in cfg["cidades"] if c.get("ativo", True)]
    if not cfg["cidades"]:
        sys.exit("ERRO: nenhuma cidade ativa em config/site.json")
    for c in cfg["cidades"]:
        if c.get("dados") and not c.get("operadoras"):
            sys.exit(f"ERRO: {c['nome']} tem planilha mas nenhuma operadora em config/site.json")

    if len(cfg["cidades"]) == 1:
        unica = cfg["cidades"][0]["slug"]
        inicio = (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>{e(cfg["marca"])}</title>'
                  f'<meta http-equiv="refresh" content="0; url={unica}/"><link rel="canonical" href="{unica}/"></head>'
                  f'<body><a href="{unica}/">Abrir o comparador</a></body></html>')
    else:
        inicio = pagina_hub(cfg)
    arquivos = {"index.html": inicio, "privacidade/index.html": pagina_privacidade(cfg)}
    for c in cfg["cidades"]:
        arquivos[f"{c['slug']}/index.html"] = pagina_cidade(cfg, c)
        if (c.get("reajuste") or {}).get("ativo"):
            arquivos[f"{c['slug']}/reajuste/index.html"] = pagina_reajuste(cfg, c)
    robots = "User-agent: *\nAllow: /\n"
    if cfg.get("dominio"):
        base = cfg["dominio"].rstrip("/")
        urls = [""] + [f"{c['slug']}/" for c in cfg["cidades"]] + [
            f"{c['slug']}/reajuste/" for c in cfg["cidades"] if (c.get("reajuste") or {}).get("ativo")]
        arquivos["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
                                   "".join(f"  <url><loc>{e(base + '/' + u)}</loc><lastmod>{date.today().isoformat()}</lastmod></url>\n" for u in urls) +
                                   "</urlset>\n")
        robots += f"Sitemap: {base}/sitemap.xml\n"
    else:
        avisos.append("dominio vazio em config/site.json: sem sitemap.xml e sem link canônico (preencha quando tiver o endereço do site)")
    arquivos["robots.txt"] = robots

    import shutil
    ativos = {c["slug"] for c in cfg["cidades"]}
    for pasta in SAIDA.iterdir():
        if pasta.is_dir() and pasta.name not in ativos | {"assets", "privacidade"} and (pasta / "index.html").exists():
            shutil.rmtree(pasta)
            print("removido", pasta.relative_to(RAIZ), "(cidade desativada)")
    for rel, conteudo in arquivos.items():
        p = SAIDA / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(conteudo, encoding="utf-8")
        print("gerado", p.relative_to(RAIZ))
    for a in avisos:
        print("AVISO:", a)


if __name__ == "__main__":
    main()
