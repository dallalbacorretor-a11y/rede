# Comparador público de rede

O site público fica em `publico/`. As ferramentas internas (`index.html`, `comparativo.html`, `mapa.html`) continuam como estavam.

## Páginas
- `publico/index.html`: página inicial, com as regiões (Curitiba em destaque) e um botão para outras cidades.
- `publico/curitiba/`, `publico/joinville/`, `publico/florianopolis/`: uma página por região.
  - **Com planilha de rede** (hoje só Joinville): busca, lista pessoal, ranking de planos, filtros por categoria, bairro e plano.
  - **Sem planilha** (Curitiba e Florianópolis): o cliente monta a lista livre e envia ao especialista no WhatsApp.
- `publico/privacidade/`: aviso de privacidade (LGPD).

## Cidades no ar
Cada cidade em `config/site.json` tem `"ativo": true` ou `false`. Hoje só Curitiba está ativa: a página inicial abre direto em Curitiba.
Joinville e Florianópolis continuam configuradas. Para pôr de volta no ar, basta trocar para `true`.

## Antes de divulgar
Preencha em `config/site.json`:
- `whatsapp`: número com DDD, por exemplo `41999999999` (obrigatório).
- `marca`, `registro_susep`, `cnpj`, `email`, `instagram`.
- `dominio`: endereço do site, por exemplo `https://www.suacorretora.com.br`. Ele gera o sitemap e o link canônico.

Depois rode:

    python3 scripts/gerar_site.py

## Adicionar a rede de Curitiba (ou de qualquer cidade)
1. Copie `dados/modelo.csv` para `dados/curitiba.csv` e abra no Excel ou no Google Sheets (separador `;`).
2. Colunas:
   - `nome`
   - `categoria`: Hospital, Clinica, Lab ou Imagem
   - `bairros`: separe vários com `|`
   - `especialidades`
   - uma coluna por plano, com `1` se aceita e `0` se não aceita
3. Em `config/site.json`, na cidade Curitiba, preencha:
   - `"dados": "dados/curitiba.csv"`
   - `"operadoras"`: a `chave` de cada operadora é igual ao nome da coluna dela na planilha
   - `"fontes"`: de onde a rede foi tirada e o mês
4. Rode `python3 scripts/gerar_site.py`. A página muda sozinha para o modo comparador.

Segurança: enquanto houver alguma célula de plano em branco, a cidade continua no modo especialista, e os nomes da planilha
aparecem só como sugestões, sem dizer quais planos aceitam. Assim, uma planilha pela metade nunca mostra para o cliente que um
plano "não atende" um hospital. Use 1 para aceita e 0 para não aceita.

## Métricas (opcional)
Se o site tiver Google Analytics (gtag) ou Meta Pixel, os eventos `abrir_cotacao`, `enviar_whatsapp` e `Lead` já são registrados.

## Raio-X do Reajuste (`publico/curitiba/reajuste/`)
Calculadora para empresas e MEIs. O cliente informa operadora, número de pessoas, mensalidade, mês de aniversário e, se tiver,
o reajuste da carta. Ele vê a nova mensalidade, quanto paga a mais por mês e em 12 meses, quanto falta para o reajuste e a janela
ideal para comparar (60 a 30 dias antes). Depois envia tudo pelo WhatsApp.

Índices das operadoras: em `config/site.json`, na cidade, em `reajuste.operadoras`, coloque o índice divulgado de cada operadora
para contratos com menos de 30 pessoas (por exemplo `"unimed": 18.5`), além de `ciclo` (ex.: `"2026/2027"`) e `fonte`.
Deixe `null` para a operadora sem índice: nesse caso o site usa o número que o cliente digitar ou mostra os cenários de `cenarios`
(10%, 15% e 20%), sempre marcados como simulação.
