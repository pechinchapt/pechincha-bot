PAGINA = r"""<!doctype html>
<html lang="pt-PT">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pechincha PT · Painel</title>
<link rel="icon" href="/favicon.svg">
<style>
:root{--bg:#0f1117;--pn:#171a23;--pn2:#1f2330;--ln:#2a2f3d;--tx:#e9ebf1;--mu:#8e95a7;--am:#ffcc00;--vd:#2ecc71;--vm:#ff5c5c;--az:#4aa3ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:var(--az)}button,input,select,textarea{font:inherit;color:inherit}
.app{display:grid;grid-template-columns:200px minmax(0,1fr);min-height:100vh}
nav{background:var(--pn);border-right:1px solid var(--ln);padding:18px 12px;position:sticky;top:0;height:100vh}
.logo{display:flex;align-items:center;gap:10px;font-weight:800;font-size:17px;margin:0 6px 22px}
.logo b{background:var(--am);color:#111;border-radius:10px;width:34px;height:34px;display:grid;place-items:center;font-size:20px}
nav button{display:flex;width:100%;gap:10px;align-items:center;background:none;border:0;padding:10px 12px;border-radius:9px;cursor:pointer;color:var(--mu);text-align:left}
nav button.on,nav button:hover{background:var(--pn2);color:var(--tx)}
nav .cnt{margin-left:auto;background:var(--am);color:#111;border-radius:10px;padding:0 7px;font-size:12px;font-weight:700}
.estado{margin:18px 6px 0;font-size:12px;color:var(--mu)}.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;background:var(--vm)}.dot.ok{background:var(--vd)}
main{padding:22px 28px;max-width:1200px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:15px;margin:0 0 12px}.sub{color:var(--mu);margin:0 0 20px}
.grid{display:grid;gap:14px}.g4{grid-template-columns:repeat(4,1fr)}.g2{grid-template-columns:1fr 1fr}
.subc{display:flex;gap:14px;align-items:flex-start;flex-wrap:wrap}.subc .info{flex:1;min-width:220px}.subc .preco{font-size:22px;font-weight:800;white-space:nowrap}.subc .acoes{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.subc.cancelada{opacity:.5}.g3s{grid-template-columns:repeat(3,1fr)}.g2f{display:grid;grid-template-columns:1fr 1fr;gap:8px 12px}@media(max-width:700px){.g3s,.g2f{grid-template-columns:1fr}}
.crk{grid-template-columns:repeat(5,1fr);margin:14px 0}.crg{grid-template-columns:1.6fr 1fr;gap:14px}.crg .card h2{margin:0 0 10px;font-size:14px;color:var(--mu);font-weight:600}
.cv{position:relative;height:250px}.crf{grid-template-columns:1fr 1fr;gap:24px}.crh{font-size:14px;margin:0 0 10px}.crh .dot,.crt .dot{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:8px}.fl{margin:0 0 9px}.fl .t{display:flex;justify-content:space-between;font-size:13px;margin-bottom:4px}.fl .t span{color:var(--mu)}.fl .b{height:10px;border-radius:5px;background:var(--pn2);overflow:hidden}.fl .b i{display:block;height:100%;border-radius:5px}@media(max-width:820px){.crf{grid-template-columns:1fr}}.kpi .n.vd{color:var(--vd)}.kpi .n.vm{color:var(--vm)}
.seg{display:inline-flex;background:var(--pn);border:1px solid var(--ln);border-radius:10px;padding:3px}.seg button{background:none;border:0;color:var(--mu);padding:6px 12px;border-radius:7px;cursor:pointer;font:inherit;font-size:13px}.seg button.on{background:var(--pn2);color:var(--tx)}
.crt{width:100%;border-collapse:collapse;font-size:13px}.crt th{text-align:left;color:var(--mu);font-weight:600;padding:8px;border-bottom:1px solid var(--ln)}.crt td{padding:9px 8px;border-bottom:1px solid var(--ln)}.crt td:not(:first-child),.crt th:not(:first-child){text-align:right}
.crt .dot{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:8px;vertical-align:middle}
@media(max-width:1100px){.crk{grid-template-columns:repeat(3,1fr)}.crg{grid-template-columns:1fr}}@media(max-width:620px){.crk{grid-template-columns:1fr 1fr}}
.card{background:var(--pn);border:1px solid var(--ln);border-radius:14px;padding:16px}
.kpi .n{font-size:28px;font-weight:800}.kpi .l{color:var(--mu);font-size:12px}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.btn{background:var(--pn2);border:1px solid var(--ln);border-radius:9px;padding:8px 13px;cursor:pointer}
.btn:hover{border-color:var(--mu)}.btn.p{background:var(--am);color:#111;border-color:var(--am);font-weight:700}.btn.d{color:var(--vm)}
.btn:disabled{opacity:.5;cursor:default}
input,select,textarea{background:var(--bg);border:1px solid var(--ln);border-radius:9px;padding:9px 11px;width:100%}
textarea{min-height:110px;resize:vertical}label{display:block;font-size:12px;color:var(--mu);margin:10px 0 4px}
table{width:100%;border-collapse:collapse}td,th{padding:9px 8px;border-bottom:1px solid var(--ln);text-align:left;vertical-align:top}th{color:var(--mu);font-weight:500;font-size:12px}
.tag{display:inline-block;padding:1px 8px;border-radius:20px;font-size:12px;background:var(--pn2);color:var(--mu)}
.tag.ok{background:#173a26;color:var(--vd)}.tag.no{background:#3a1717;color:var(--vm)}.tag.am{background:#3a3217;color:var(--am)}
.msg{padding:10px 12px;border-radius:9px;margin:6px 0;background:var(--pn2)}.msg.ok{border-left:3px solid var(--vd)}.msg.no{border-left:3px solid var(--vm)}
.toast{position:fixed;right:20px;bottom:20px;background:var(--pn2);border:1px solid var(--ln);padding:12px 16px;border-radius:10px;display:none;max-width:380px;z-index:9}
.subtabs{display:flex;gap:4px;margin:0 0 18px;border-bottom:1px solid var(--ln);overflow-x:auto;scrollbar-width:none}.subtabs:empty{display:none}
.subtabs button{background:none;border:0;border-bottom:2px solid transparent;color:var(--mu);padding:8px 14px;font:inherit;font-size:14px;cursor:pointer;white-space:nowrap;margin-bottom:-1px}
.subtabs button:hover{color:var(--tx)}.subtabs button.on{color:var(--tx);border-bottom-color:var(--am);font-weight:600}
.sec{display:none}.sec.on{display:block}.mu{color:var(--mu)}.small{font-size:12px}
.integ{display:grid;grid-template-columns:1fr auto;gap:8px;align-items:end}
.prev{display:grid;grid-template-columns:260px 1fr;gap:16px}.prev img{width:100%;border-radius:10px}
pre{white-space:pre-wrap;background:var(--bg);border:1px solid var(--ln);border-radius:9px;padding:10px;margin:0;font:13px/1.4 system-ui}
.net{border-left:4px solid var(--am)}.net.tg{border-color:#2aabee}.net.fb{border-color:#1877f2}.net.ig{border-color:#e1306c}
.g5{grid-template-columns:repeat(5,1fr)}.mini .n{font-size:22px;font-weight:800}.mini .l{font-size:11px;color:var(--mu)}
.semana{display:grid;grid-template-columns:repeat(7,1fr);gap:8px}.dia{background:var(--pn);border:1px solid var(--ln);border-radius:12px;padding:10px;min-height:180px}
.dia.hoje{border-color:var(--am);box-shadow:0 0 0 1px var(--am)}.dia h3{margin:0 0 8px;font-size:13px}.tk{display:flex;gap:6px;align-items:flex-start;font-size:12px;margin:6px 0;line-height:1.3}
.tk input{width:auto;margin-top:2px}.tk.ok span{opacity:.45;text-decoration:line-through}.tk .x{margin-left:auto;cursor:pointer;color:var(--mu);border:0;background:none;padding:0 2px}
.barra{height:10px;background:var(--pn2);border-radius:10px;overflow:hidden}.barra i{display:block;height:100%;background:var(--am)}
.lista li{margin:6px 0}.fase{border-left:3px solid var(--ln);padding-left:12px;margin:10px 0}.fase.on{border-color:var(--am)}
@media(max-width:820px){.semana{grid-template-columns:1fr}.g5{grid-template-columns:1fr 1fr}}
.grp{font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--mu);margin:16px 12px 4px;opacity:.75}
nav .cnt.alerta{background:var(--vm);color:#fff}
.btn.grande{padding:11px 18px;font-weight:700}
.estadoGeral{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 14px}.eg{display:flex;align-items:center;gap:7px;background:var(--pn);border:1px solid var(--ln);border-radius:20px;padding:6px 12px;font-size:12.5px;cursor:pointer}
.eg i{width:8px;height:8px;border-radius:50%;background:var(--vm)}.eg.ok i{background:var(--vd)}.eg.am i{background:var(--am)}
.atencao{margin-bottom:14px;border-color:#5a4a10}.at{display:flex;gap:10px;align-items:center;padding:8px 0;border-bottom:1px solid var(--ln)}.at:last-child{border:0}.at span{flex:1}
.g5k{grid-template-columns:repeat(5,1fr)}.acc>h2{cursor:pointer;user-select:none;display:flex;align-items:center;gap:6px;margin:0}.acc>h2:after{content:'▾';margin-left:auto;color:var(--mu);transition:.15s}
.acc.fechado>h2:after{transform:rotate(-90deg)}.acc.fechado>.corpo{display:none}.acc>.corpo{margin-top:12px}
@media(max-width:820px){nav{flex-wrap:nowrap!important;overflow-x:auto;position:sticky!important;top:0;z-index:5;padding:8px!important}nav button{white-space:nowrap}nav .grp{display:none}nav button{flex:0 0 auto;padding:8px 10px}.g5k{grid-template-columns:1fr 1fr}}
.chk{display:flex;gap:8px;align-items:center;margin:8px 0}.chk input{width:auto}
@media(max-width:820px){.app{grid-template-columns:minmax(0,1fr)}main{padding:14px!important}nav{position:static;height:auto;display:flex;flex-wrap:wrap;gap:4px}nav button{width:auto}.logo,.estado{display:none}.g4{grid-template-columns:1fr 1fr}.g2,.prev{grid-template-columns:1fr}main{padding:16px}}
</style>
</head>
<body>
<div class="app">
<nav>
  <div class="logo"><b>P</b>Pechincha PT</div>
  <button data-g="inicio" class="on">🏠 Início</button>
  <button data-g="pub">📦 Publicações <span class="cnt" id="nFila">0</span></button>
  <button data-g="cresc">📈 Crescimento</button>
  <button data-g="conf">⚙️ Definições <span class="cnt alerta" id="nInt" style="display:none"></span></button>
  <div class="estado" style="display:none"><div><span class="dot" id="dBot"></span><span id="tBot">Bot</span></div><div style="margin-top:6px" id="tPausa"></div></div>
</nav>
<main>
<div class="subtabs" id="subtabs"></div>

<section class="sec on" id="s-inicio">
  <div class="row" style="justify-content:space-between;align-items:flex-start"><div><h1>Olá 👋</h1><p class="sub" id="resumo">A carregar…</p></div>
    <button class="btn grande" id="bPausaTopo" onclick="pausa()">⏸ Pausar</button></div>
  <div class="estadoGeral" id="estadoGeral"></div>
  <div class="card atencao" id="cAtencao"><h2>👀 Precisa da tua atenção</h2><div id="atencao"></div></div>
  <div class="grid g5k">
    <div class="card kpi"><div class="n" id="kHoje">–</div><div class="l">publicações hoje</div></div>
    <div class="card kpi"><div class="n" id="kFila">–</div><div class="l">na fila</div></div>
    <div class="card kpi"><div class="n" id="kMembros">–</div><div class="l">membros no Telegram <span id="kMembrosEv"></span></div></div>
    <div class="card kpi"><div class="n" id="kSeg">–</div><div class="l">seguidores FB · IG</div></div>
    <div class="card kpi"><div class="n" id="kVendas">–</div><div class="l">vendas (missão 10 em 30 dias)</div></div>
  </div>
  <div class="card" style="margin-top:14px"><h2>⚡ Ações rápidas</h2><div class="row">
    <button class="btn" onclick="ir('adicionar')">➕ Adicionar links</button>
    <button class="btn" onclick="if(confirm('Publicar e fixar o Top 10 de hoje no canal?'))acao('/api/top10',{},null)">🏆 Publicar Top 10</button>
    <button class="btn" onclick="acao('/api/story',{},null)">📸 Story agora</button>
    <button class="btn" onclick="acao('/api/kit',{},null)">📲 Kit de story com link</button>
    <button class="btn" onclick="if(confirm('Publicar e fixar a mensagem de boas-vindas no canal?'))acao('/api/boasvindas',{},null)">👋 Boas-vindas fixada</button>
    <button class="btn" onclick="atualizarRedes()">🔄 Atualizar métricas</button></div></div>
  <div class="grid g2" style="margin-top:14px">
    <div class="card"><h2>Publicações por dia</h2><div id="grafDias"></div><p class="small mu" id="porRede"></p></div>
    <div class="card"><h2>Crescimento do canal</h2><div id="grafMembros"></div></div>
  </div>
  <div class="grid g2" style="margin-top:14px">
    <div class="card"><h2>🏆 Top de hoje</h2><div id="top10"></div></div>
    <div class="card"><h2>💶 Amazon Afiliados</h2><div id="prazo"></div>
      <div class="row" style="margin-top:8px"><label style="margin:0">Vendas totais até agora</label><input id="vendasAmz" type="number" min="0" style="width:90px"><button class="btn" onclick="acao('/api/ajustes',{vendas_amazon:+$('vendasAmz').value||0},'Guardado ✅')">Guardar</button></div>
      <p class="small mu" style="margin-top:12px">Cliques e vendas por ID de rastreamento:</p><div id="tags" class="small"></div>
      <p class="small"><a href="https://afiliados.amazon.es/home/reports" target="_blank" rel="noopener">Abrir relatórios da Amazon ↗</a></p></div>
  </div>
</section>

<section class="sec" id="s-adicionar">
  <h1>Adicionar links</h1><p class="sub">Cola um ou vários links (um por linha). Junta o nome e o preço na mesma linha, se souberes. Também podes mandar tudo ao @pechinchapt_bot no Telegram, ou reencaminhar posts de outros canais.</p>
  <div class="card">
    <textarea id="links" placeholder="https://www.amazon.es/dp/B0ABC12345 Auriculares XYZ 19,99€ antes 29,99€
https://amzn.eu/d/abc Fritadeira de ar 5,5L -34% cupão PROMO5"></textarea>
    <div class="row" style="margin-top:10px"><button class="btn p" id="bLinks" onclick="adicionar()">Pôr na fila</button><span class="mu small">O teu link de afiliado, a imagem e o texto são feitos automaticamente.</span></div>
    <div id="resLinks" style="margin-top:10px"></div>
  </div>
</section>

<section class="sec" id="s-fila">
  <h1>Fila</h1><p class="sub" id="filaSub"></p>
  <div class="row" style="margin-bottom:12px"><button class="btn" id="bPausa" onclick="pausa()">⏸ Pausar</button>
    <button class="btn d" onclick="if(confirm('Esvaziar a fila toda?'))acao('/api/fila/limpar',{},'Fila esvaziada')">Esvaziar fila</button></div>
  <div class="card"><table><thead><tr><th>Sai às</th><th>Produto</th><th>Preço</th><th>Origem</th><th></th></tr></thead><tbody id="tFila"></tbody></table></div>
  <div class="card" id="cartaoPrev" style="margin-top:14px;display:none"><h2>Pré-visualização</h2><div class="prev"><img id="pImg" alt=""><div><label>Telegram</label><pre id="pTg"></pre><label>Facebook</label><pre id="pFb"></pre></div></div></div>
</section>

<section class="sec" id="s-publicadas">
  <h1>Publicadas</h1><p class="sub">Últimos 7 dias. Total desde o início: <b id="total">0</b></p>
  <div class="card"><table><thead><tr><th>Quando</th><th>Produto</th><th>Desconto</th><th>Redes</th></tr></thead><tbody id="tPub"></tbody></table></div>
</section>


<section class="sec" id="s-redes">
  <h1>Redes sociais</h1><p class="sub" id="redesSub">Engajamento de cada rede, últimos 7 dias.</p>
  <div class="row" style="margin-bottom:12px"><button class="btn p" id="bRedes" onclick="atualizarRedes()">Atualizar métricas agora</button><span class="small mu">Atualiza sozinho de 3 em 3 horas.</span></div>
  <div class="card" style="margin-bottom:14px"><h2>🔗 De onde vêm os membros</h2>
    <p class="small mu">Usa um link de convite diferente em cada sítio (anúncio, bio do Instagram, site, grupos). O bot conta quem entra e quem sai por cada um. Quem entra pelo link público (t.me/pechinchapt) aparece em "Link público". <b>No anúncio de sexta usa o link "Anúncio Facebook".</b></p>
    <table><thead><tr><th>Origem</th><th>Link (toca para copiar)</th><th>Entraram</th><th>Hoje</th><th>7 dias</th><th>Saíram</th><th>Ficaram</th></tr></thead><tbody id="tConv"></tbody></table>
    <div class="row" style="margin-top:10px"><button class="btn p" onclick="acao('/api/convites/recomendados',{},null)">Criar os links recomendados</button><input id="convNome" placeholder="Novo link: ex. Reel dezembro" style="width:240px"><button class="btn" onclick="acao('/api/convites/criar',{nome:$('convNome').value},'Link criado ✅');$('convNome').value=''">Criar</button></div></div>
  <div class="card" style="margin-bottom:14px"><h2>📸 Stories do Instagram</h2>
    <p class="small mu">Saem sozinhas às 11:30, 13:30, 18:30 e 21:00 (a última é o Top 3). A API não deixa pôr o sticker de link: às 19:00 o kit chega ao teu Telegram para publicares uma à mão.</p>
    <div class="row"><span id="storiesHoje" class="tag"></span><button class="btn" onclick="acao('/api/story',{},null)">Publicar story agora</button><button class="btn" onclick="acao('/api/story',{top3:true},null)">Story Top 3</button><button class="btn" onclick="acao('/api/kit',{},null)">Mandar-me o kit com link</button></div></div>
  <div class="card" style="margin-bottom:14px"><h2>Comparação</h2><div id="redesComp"></div></div>
  <div id="redesCards" class="grid"></div>
</section>

<section class="sec" id="s-marketing">
  <h1>Marketing</h1><p class="sub">O plano para fazer crescer a Pechincha PT: o que fazer em cada dia da semana, metas e o que evitar. Às 09:05 o bot manda-te no Telegram as tarefas do dia.</p>
  <div class="grid g2" style="margin-bottom:14px">
    <div class="card"><h2>🧭 Metas do canal <span class="mu small" id="mkRitmo"></span></h2><div id="mkMarcos"></div></div>
    <div class="card"><h2>💶 Missão: 10 vendas em 30 dias <span class="mu small">(liberta a API da Amazon)</span></h2><div id="mkMissao"></div></div>
  </div>
  <div class="card" style="margin-bottom:14px"><div class="row" style="justify-content:space-between"><h2 style="margin:0">Esta semana <span class="mu small" id="mkSemana"></span></h2><b id="mkProg"></b></div>
    <div class="barra" style="margin:10px 0 14px"><i id="mkBarra" style="width:0"></i></div>
    <div class="semana" id="mkCal"></div>
    <details style="margin-top:12px"><summary class="mu" style="cursor:pointer">➕ Nova tarefa</summary>
      <div class="grid g4" style="margin-top:8px"><div><label>Dia</label><select id="mkDia"><option value="-1">Todos os dias</option><option value="0">Segunda</option><option value="1">Terça</option><option value="2">Quarta</option><option value="3">Quinta</option><option value="4">Sexta</option><option value="5">Sábado</option><option value="6">Domingo</option></select></div>
      <div><label>Rede</label><select id="mkRede"><option>todas</option><option>telegram</option><option>facebook</option><option>instagram</option><option>outras</option></select></div>
      <div style="grid-column:span 2"><label>Tarefa</label><input id="mkTit" placeholder="Ex.: Publicar Reel com as 3 melhores do dia"></div></div>
      <label>Como / porquê (opcional)</label><input id="mkNota">
      <div class="row" style="margin-top:8px"><button class="btn p" onclick="mkNova()">Juntar ao calendário</button></div></details>
  </div>
  <div class="grid g2">
    <div class="card"><h2>🎯 Metas</h2><div id="mkMetas"></div></div>

    <div class="card"><h2>✅ Fazer</h2><ul class="lista small">
      <li>Publicar todos os dias, com regularidade: o canal tem de parecer vivo.</li>
      <li>Story com link todos os dias às 19h (o kit chega ao Telegram).</li>
      <li>Partilhar o Top 10 em grupos de promoções, 1 vez por semana em cada grupo.</li>
      <li>Responder a todos os comentários e mensagens no próprio dia.</li>
      <li>Usar promoções fortes (≥ 50 % ou mínimo histórico) como "isco" no Facebook e no Instagram.</li>
      <li>Pedir aos membros que partilhem o canal (na mensagem fixada e no Top 10).</li>
      <li>Ver todas as semanas o que teve mais visualizações e cliques e fazer mais disso.</li>
    </ul></div>
    <div class="card"><h2>⛔ Não fazer</h2><ul class="lista small">
      <li>Fazer spam em grupos (várias vezes por dia ou contra as regras) leva a banimentos.</li>
      <li>Comprar seguidores ou membros: estragam o alcance e não compram nada.</li>
      <li>Clicar nos teus próprios links para comprar: a Amazon não paga comissões nessas compras e pode suspender a conta.</li>
      <li>Pôr links da Amazon em anúncios pagos, emails ou PDFs: as regras de afiliado proíbem.</li>
      <li>Usar o logótipo da Amazon nas imagens, ou publicar preços sem a data e a hora.</li>
      <li>Prometer preços que já mudaram: confirma as promoções antigas antes de as partilhar à mão.</li>
      <li>Publicar 50 posts por dia no Instagram: o alcance cai e a conta pode ser limitada.</li>
    </ul></div>
    <div class="card"><h2>🕐 Quando publicar</h2><div id="mkHoras" class="small"></div></div>
    <div class="card"><h2>💡 Ideias</h2><div class="integ"><input id="mkIdeia" placeholder="Ex.: Especial Black Friday, sorteio aos 500 membros…" onkeydown="if(event.key==='Enter')mkIdeia()"><button class="btn p" onclick="mkIdeia()">Guardar</button></div><div id="mkIdeias" style="margin-top:10px"></div></div>
  </div>
</section>

<section class="sec" id="s-integracoes">
  <h1>Integrações</h1><p class="sub">Liga aqui as tuas contas. As chaves ficam guardadas só neste computador, no ficheiro .env, e nunca voltam a aparecer completas.</p>
  <div class="grid g2">
    <div class="card"><h2>✈️ Telegram <span id="iTg"></span></h2>
      <label>Token do bot (do @BotFather)</label><div class="integ"><input id="TELEGRAM_BOT_TOKEN" type="password" autocomplete="off"><button class="btn p" onclick="guardar(['TELEGRAM_BOT_TOKEN'])">Guardar</button></div>
      <label>Canal onde publica</label><div class="integ"><input id="TELEGRAM_CHAT_ID"><button class="btn" onclick="guardar(['TELEGRAM_CHAT_ID'])">Guardar</button></div>
      <p class="small mu" id="iDono"></p></div>
    <div class="card"><h2>📘 Facebook + 📸 Instagram <span id="iMeta"></span></h2>
      <p class="small mu">1) Em <a href="https://developers.facebook.com/tools/explorer/" target="_blank" rel="noopener">Graph API Explorer ↗</a> escolhe a app "Pechincha PT Publicador", adiciona as permissões <code>pages_show_list, pages_manage_posts, pages_read_engagement, instagram_basic, instagram_content_publish, business_management</code> e carrega em "Generate Access Token". 2) Cola aqui o token e o App Secret (em developers.facebook.com › a tua app › Definições › Básico). O painel troca-os por um token permanente da Página. O App Secret não fica guardado.</p>
      <label>App ID</label><input id="metaApp">
      <label>App Secret</label><input id="metaSecret" type="password" autocomplete="off">
      <label>Token de utilizador (Graph API Explorer)</label><input id="metaToken" type="password" autocomplete="off">
      <div class="row" style="margin-top:10px"><button class="btn p" onclick="ligarMeta()">Ligar Facebook e Instagram</button><button class="btn d" onclick="if(confirm('Desligar Facebook e Instagram?'))acao('/api/meta/desligar',{},'Desligado')">Desligar</button></div></div>
    <div class="card" style="grid-column:1/-1"><h2>📥 Ler canais de promoções automaticamente <span id="iCan"></span></h2>
      <p class="small mu">O bot lê os canais que escolheres com a tua conta do Telegram (só leitura). Cada promoção nova da Amazon.es vai para a fila com o <b>teu</b> link, a tua imagem e o teu texto. 1) Em <a href="https://my.telegram.org/apps" target="_blank" rel="noopener">my.telegram.org › API development tools ↗</a> cria uma app (qualquer nome) e copia o <b>api_id</b> e o <b>api_hash</b>. 2) Põe aqui com o teu número e carrega em "Enviar código". 3) Escreve o código que o Telegram te manda.</p>
      <div id="canLogin" class="grid g2">
        <div><label>api_id</label><input id="canId" autocomplete="off"></div>
        <div><label>api_hash</label><input id="canHash" type="password" autocomplete="off"></div>
        <div><label>Telemóvel (com +351)</label><input id="canTel" placeholder="+3519…" autocomplete="off"></div>
        <div style="display:flex;align-items:end"><button class="btn p" onclick="canCodigo()">Enviar código</button></div>
        <div id="canPasso2" style="display:none"><label>Código que recebeste no Telegram</label><input id="canCod" autocomplete="one-time-code"></div>
        <div id="canPasso3" style="display:none"><label>Palavra-passe de verificação em 2 passos</label><input id="canPw" type="password" autocomplete="off"></div>
        <div id="canEntrar" style="display:none;align-items:end"><button class="btn p" onclick="canEntrar()">Entrar</button></div>
      </div>
      <div id="canLigado" style="display:none">
        <div class="row"><span id="canConta" class="tag ok"></span><button class="btn" onclick="canLista()">Escolher canais</button><button class="btn d" onclick="if(confirm('Terminar a sessão de leitura?'))acao('/api/canais/sair',{},'Sessão terminada')">Sair</button></div>
        <div class="grid g2" style="margin-top:10px">
          <div class="chk"><input type="checkbox" id="canAtivo"> Ler e publicar automaticamente</div>
          <div class="row"><label style="margin:0">Máx. por hora</label><input id="canMax" type="number" min="1" max="30" style="width:80px"><label style="margin:0">Desconto mín. %</label><input id="canDesc" type="number" min="0" max="90" style="width:80px"><button class="btn" onclick="canGuardar()">Guardar</button></div>
        </div>
        <div id="canListaBox" style="margin-top:10px"></div>
        <p class="small mu" id="canStats"></p>
      </div>
    </div>
    <div class="card" style="grid-column:1/-1"><h2>🖥️ Servidor 24 h <span id="iSrv"></span></h2>
      <div id="srvPC">
      <p class="small mu">Passa o bot para um servidor para funcionar sem o PC ligado. Precisas do GitHub ligado (cartão "Site automático").</p>
      <ol class="small" style="line-height:1.7">
        <li>Carrega em <b>Enviar código para o GitHub</b> e copia o comando que aparece.</li>
        <li>Na consola do servidor (Hetzner › o teu servidor › Consola), cola o comando e espera 2–3 minutos. No fim aparece o endereço e a palavra-passe do painel do servidor.</li>
        <li>Aqui, carrega em <b>Exportar dados</b> (descarrega um .zip com as chaves e a sessão — é secreto, não o partilhes).</li>
        <li><b>Fecha o bot neste PC</b> (a janela preta). Nunca deixes os dois ligados ao mesmo tempo.</li>
        <li>Abre o painel do servidor › Integrações › Servidor › <b>Importar dados</b> e escolhe o .zip.</li></ol>
      <div class="row"><button class="btn p" onclick="srvCodigo()">1. Enviar código para o GitHub</button><a class="btn" href="/api/exportar">3. Exportar dados (.zip)</a></div>
      <pre id="srvCmd" style="display:none;margin-top:10px;user-select:all"></pre></div>
      <div id="srvAtu" style="display:none;margin:10px 0"><button class="btn p" onclick="if(confirm('Ir buscar a versão mais recente do programa ao GitHub e reiniciar o bot?'))acao('/api/atualizar-programa',{},'A atualizar…')">⬇️ Atualizar programa</button> <span class="mu small">Vai buscar ao GitHub a última versão e reinicia (uns 30 s).</span></div>
      <div id="srvImp"><label>Importar dados exportados do PC (.zip)</label><div class="row"><input type="file" id="srvZip" accept=".zip" style="width:auto"><button class="btn p" onclick="srvImportar()">Importar e reiniciar</button></div></div>
    </div>
    <div class="card"><h2>🌐 Site automático <span id="iSite"></span></h2>
      <p class="small mu">Uma página com as últimas promoções e o Top de hoje, atualizada sozinha de hora a hora (GitHub Pages, grátis). Serve de "site" na Amazon Afiliados. 1) Cria conta em <a href="https://github.com/signup" target="_blank" rel="noopener">github.com ↗</a>. 2) Em <a href="https://github.com/settings/tokens/new?scopes=public_repo&description=Pechincha%20PT" target="_blank" rel="noopener">Settings › Tokens ↗</a> cria um token com a permissão <code>public_repo</code> e sem prazo. 3) Cola-o aqui.</p>
      <div id="siteForm"><label>Token do GitHub</label><div class="integ"><input id="siteToken" type="password" autocomplete="off"><button class="btn p" onclick="siteLigar()">Ligar e publicar</button></div></div>
      <div id="siteOk" style="display:none"><p>✅ <a id="siteUrl" target="_blank" rel="noopener"></a> <span class="small mu" id="siteUlt"></span></p><div class="row"><button class="btn" onclick="acao('/api/site/publicar',{forcar:true},'Site atualizado ✅')">Atualizar agora</button></div><p class="small mu">Regista este endereço na Amazon Afiliados › Conta › Gerir os teus sites. Pode demorar alguns minutos a aparecer na 1.ª vez.</p></div></div>
    <div class="card"><h2>🚨 Alerta se o bot parar <span id="iHc"></span></h2>
      <p class="small mu">Para viagens: se o bot parar, recebes um email. 1) Cria conta grátis em <a href="https://healthchecks.io" target="_blank" rel="noopener">healthchecks.io ↗</a>. 2) Cria um "check" com período de 5 minutos e tolerância de 10. 3) Copia o URL de ping (https://hc-ping.com/…) e cola aqui.</p>
      <div class="integ"><input id="hcUrl" placeholder="https://hc-ping.com/…" autocomplete="off"><button class="btn" onclick="acao('/api/healthcheck',{url:$('hcUrl').value},'Alerta ligado ✅');$('hcUrl').value=''">Guardar</button></div></div>
    <div class="card"><h2>📦 Amazon Afiliados</h2>
      <label>Tag principal (Telegram)</label><div class="integ"><input id="AMAZON_TAG"><button class="btn" onclick="guardar(['AMAZON_TAG'])">Guardar</button></div>
      <label>Tag para o Facebook (opcional)</label><div class="integ"><input id="AMAZON_TAG_FACEBOOK" placeholder="ex.: pechinchafb-21"><button class="btn" onclick="guardar(['AMAZON_TAG_FACEBOOK'])">Guardar</button></div>
      <label>Tag para o Instagram (opcional)</label><div class="integ"><input id="AMAZON_TAG_INSTAGRAM" placeholder="ex.: pechinchaig-21"><button class="btn" onclick="guardar(['AMAZON_TAG_INSTAGRAM'])">Guardar</button></div>
      <p class="small mu">As tags extra criam-se em afiliados.amazon.es › Gerir IDs de rastreamento. Servem para saber que rede vende mais.</p>
      <details><summary class="mu small" style="cursor:pointer">Creators API (só depois de 10 vendas em 30 dias)</summary>
        <label>Credential ID</label><input id="AMAZON_CREDENTIAL_ID" type="password" autocomplete="off">
        <label>Credential Secret</label><input id="AMAZON_CREDENTIAL_SECRET" type="password" autocomplete="off">
        <div class="row" style="margin-top:8px"><button class="btn" onclick="guardar(['AMAZON_CREDENTIAL_ID','AMAZON_CREDENTIAL_SECRET'])">Guardar</button></div></details></div>
    <div class="card"><h2>🛒 AliExpress <span id="iAli"></span></h2>
      <p class="small mu">Pede acesso em portals.aliexpress.com › Tools › API. Com isto ligado, o bot procura promoções sozinho de hora a hora.</p>
      <label>App Key</label><input id="ALIEXPRESS_APP_KEY" type="password" autocomplete="off">
      <label>App Secret</label><input id="ALIEXPRESS_APP_SECRET" type="password" autocomplete="off">
      <label>Tracking ID</label><input id="ALIEXPRESS_TRACKING_ID">
      <div class="row" style="margin-top:8px"><button class="btn" onclick="guardar(['ALIEXPRESS_APP_KEY','ALIEXPRESS_APP_SECRET','ALIEXPRESS_TRACKING_ID'])">Guardar</button></div></div>
  </div>
</section>

<section class="sec" id="s-definicoes">
  <h1>Definições</h1><p class="sub">Mudam na hora, sem reiniciar.</p>
  <div class="grid g2">
    <div class="card"><h2>Publicação</h2>
      <label>Minutos entre publicações</label><input id="minutos_entre_posts" type="number" min="0" max="240">
      <label>Horário (hora de Portugal; vazio = 24 h)</label><input id="horario_ativo" placeholder="08:00-23:30">
      <label>Não repetir o mesmo produto durante (dias)</label><input id="nao_repetir_dias" type="number" min="0">
      <label>Redes</label>
      <div class="chk"><input type="checkbox" id="r_telegram"> Telegram</div>
      <div class="chk"><input type="checkbox" id="r_facebook"> Facebook</div>
      <div class="chk"><input type="checkbox" id="r_instagram"> Instagram</div></div>
    <div class="card"><h2>Limites por rede</h2>
      <p class="small mu">O Telegram leva tudo o que passa no filtro. O Facebook e o Instagram ficam só com as melhores (nota = desconto + bónus por mínimo histórico, cupão e preço baixo), até ao limite do dia.</p>
      <div class="grid g2"><div><label>Facebook por dia</label><input id="fb_por_dia" type="number" min="0"></div><div><label>Nota mínima Facebook</label><input id="fb_nota_min" type="number" min="0"></div>
      <div><label>Instagram (feed) por dia</label><input id="ig_por_dia" type="number" min="0"></div><div><label>Nota mínima Instagram</label><input id="ig_nota_min" type="number" min="0"></div>
      <div><label>Stories por dia</label><input id="stories_por_dia" type="number" min="0"></div></div></div>
    <div class="card"><h2>Aspeto da publicação</h2>
      <label>Estilo da imagem</label><select id="estilo_imagem"><option value="pechincha">Pechincha (foto + pílula amarela com o preço)</option><option value="escuro">Escuro (azul-noite + amarelo)</option><option value="claro">Claro (branco tipo loja, preço vermelho)</option><option value="amarelo">Amarelo (cor da marca, preço enorme)</option></select>
      <label>Estilo do texto</label><select id="estilo_texto"><option value="dibbs">Direto (🔥 -34% | preço · ▪️ título)</option><option value="completo">Completo (preço, mínimo, cupão, urgência, confiança)</option><option value="minimo">Mínimo (título, preço, link)</option></select>
      <p class="small mu">Vê o resultado na Fila › 👁 pré-visualizar.</p></div>
    <div class="card"><h2>Texto e Top 10</h2>
      <div class="chk"><input type="checkbox" id="urgencia"> Frase de urgência ("os preços mudam a qualquer momento")</div>
      <div class="chk"><input type="checkbox" id="botao_comparar"> Botão "Comparar preços" (KuantoKusta). Atenção: leva gente para fora do teu link.</div>
      <div class="chk"><input type="checkbox" id="top10_ativo"> Publicar e fixar o Top 10 todos os dias</div>
      <label>Hora do Top 10 (aplica-se no próximo arranque)</label><input id="top10_hora" placeholder="21:30">
      <h2 style="margin-top:18px">Busca automática</h2>
      <div class="chk"><input type="checkbox" id="ali_ativa"> AliExpress (precisa das chaves)</div>
      <div class="chk"><input type="checkbox" id="amazon_ativa"> Amazon Creators API (precisa de 10 vendas)</div>
      <label>Desconto mínimo na busca automática (%)</label><input id="desconto_minimo" type="number" min="0" max="95">
      <label>Palavras bloqueadas (separadas por vírgulas)</label><input id="palavras_bloqueadas"></div>
  </div>
  <div class="row" style="margin-top:14px"><button class="btn p" onclick="guardarAjustes()">Guardar definições</button></div>
</section>

<section class="sec" id="s-notas">
  <h1>Notas e tarefas</h1><p class="sub">Também podes juntar notas pelo Telegram com /nota.</p>
  <div class="card"><div class="integ"><input id="novaNota" placeholder="Ex.: pedir acesso à API do AliExpress" onkeydown="if(event.key==='Enter')novaNota()"><button class="btn p" onclick="novaNota()">Juntar</button></div>
  <div id="lNotas" style="margin-top:12px"></div></div>
</section>

<section class="sec" id="s-cresc">
  <div class="row" style="justify-content:space-between;align-items:flex-end"><div><h1>Crescimento</h1><p class="sub">De onde vêm os membros, quem sai e o que o site gera. Atualiza sozinho.</p></div>
    <div class="seg" id="crDias"><button data-d="7">7 dias</button><button data-d="30" class="on">30 dias</button><button data-d="90">90 dias</button></div></div>
  <div class="grid crk">
    <div class="card kpi"><div class="n" id="crM">–</div><div class="l">membros no Telegram</div></div>
    <div class="card kpi"><div class="n vd" id="crE">–</div><div class="l">entradas · 7 dias</div></div>
    <div class="card kpi"><div class="n vm" id="crS">–</div><div class="l">saídas · 7 dias</div></div>
    <div class="card kpi"><div class="n" id="crC">–</div><div class="l">cliques em promoções · 7 dias</div></div>
    <div class="card kpi"><div class="n" id="crT">–</div><div class="l">site → Telegram <span id="crTs"></span></div></div>
  </div>
  <div class="card" style="margin-bottom:14px"><h2 style="margin:0 0 4px">Funil do site <span class="sub" id="crFp" style="font-weight:400"></span></h2>
    <p class="sub" style="margin:0 0 12px">Quem chega ao site, carrega numa promoção, carrega no botão do Telegram e entra no canal. Quem vem do anúncio é identificado pelo código que o Facebook põe no link.</p>
    <div class="grid crf"><div><h3 class="crh"><span class="dot" style="background:#ffcc00"></span>Vindos do anúncio</h3><div id="crFa"></div></div><div><h3 class="crh"><span class="dot" style="background:#4aa3ff"></span>Outras visitas</h3><div id="crFo"></div></div></div></div>
  <div class="grid crg">
    <div class="card"><h2>Membros no Telegram</h2><div class="cv"><canvas id="chM"></canvas></div></div>
    <div class="card"><h2>Origem dos membros</h2><div class="cv"><canvas id="chO"></canvas></div></div>
    <div class="card"><h2>Entradas por dia e por origem</h2><div class="cv"><canvas id="chE"></canvas></div></div>
    <div class="card"><h2>Visitas e cliques no site</h2><div class="cv"><canvas id="chC"></canvas></div></div>
  </div>
  <div class="card" style="margin-top:14px"><h2>Links de convite</h2><div style="overflow-x:auto"><table class="crt"><thead><tr><th>Origem</th><th>Hoje</th><th>7 dias</th><th>Total</th><th>Saídas</th><th>Ficaram</th><th>Retenção</th></tr></thead><tbody id="crL"></tbody></table></div></div>
  <div class="card" style="margin-top:14px"><h2>Canais concorrentes no Telegram</h2><p class="sub" style="margin:0 0 10px">Membros dos canais de promoções que a tua conta segue, medidos de hora a hora. A variação aparece a partir do 2.º dia.</p>
    <div class="cv" style="height:220px;margin-bottom:12px"><canvas id="chK"></canvas></div>
    <div style="overflow-x:auto"><table class="crt"><thead><tr><th>Canal</th><th>Membros</th><th>24 h</th><th>7 dias</th><th>30 dias</th></tr></thead><tbody id="crK"></tbody></table></div></div>
  <div class="card" style="margin-top:14px"><h2>Promoções mais clicadas hoje</h2><div id="crP" class="sub"></div></div>
</section>

<section class="sec" id="s-subs">
  <h1>Subscrições e custos</h1><p class="sub">Tudo o que o negócio paga, quanto e onde cancelar. O botão "Cancelar" abre a página do serviço com as instruções — o cancelamento é feito lá por ti.</p>
  <div class="grid g3s">
    <div class="card kpi"><div class="n" id="subMes">–</div><div class="l">por mês (subscrições ativas)</div></div>
    <div class="card kpi"><div class="n" id="subAno">–</div><div class="l">por ano</div></div>
    <div class="card kpi"><div class="n" id="subUni">–</div><div class="l">pagamentos únicos (anúncios, etc.)</div></div>
  </div>
  <div id="lSubs" style="margin-top:14px;display:flex;flex-direction:column;gap:10px"></div>
  <div class="card" style="margin-top:14px"><h2 id="subFormTit">➕ Juntar subscrição</h2>
    <input type="hidden" id="subId">
    <div class="g2f"><div><label>Nome</label><input id="subNome" placeholder="Ex.: Canva Pro"></div><div><label>Para que serve</label><input id="subPara" placeholder="Ex.: criativos dos anúncios"></div>
    <div><label>Preço (€)</label><input id="subPreco" type="number" step="0.01" min="0"></div><div><label>Ciclo</label><select id="subCiclo"><option value="mes">por mês</option><option value="ano">por ano</option><option value="unico">pagamento único</option><option value="gratis">grátis</option></select></div>
    <div><label>Começa a</label><input id="subIni" type="date"></div><div><label>Estado</label><select id="subEst"><option value="ativa">ativa</option><option value="planeada">planeada</option><option value="cancelada">cancelada</option></select></div>
    <div><label>Link para gerir</label><input id="subGerir" placeholder="https://…"></div><div><label>Link para cancelar</label><input id="subCanc" placeholder="https://…"></div></div>
    <label>Como cancelar (nota)</label><input id="subComo" placeholder="Ex.: Definições → Faturação → Cancelar plano">
    <div class="row" style="margin-top:10px"><button class="btn p" onclick="guardarSub()">Guardar</button><button class="btn" onclick="limparSub()">Limpar</button></div>
  </div>
</section>

<section class="sec" id="s-diagnostico">
  <h1>Diagnóstico</h1><p class="sub">Se alguma coisa não está a sair, começa aqui.</p>
  <div class="row" style="margin-bottom:12px"><button class="btn p" onclick="diagnostico()">Verificar agora</button><button class="btn" onclick="if(confirm('Reiniciar o bot?'))acao('/api/reiniciar',{},'A reiniciar…')">Reiniciar o bot</button></div>
  <div class="card" id="lDiag"><span class="mu">Carrega em "Verificar agora".</span></div>
</section>

</main></div>
<div class="toast" id="toast"></div>
<script>
let E=null;const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const eur=v=>v==null?'':v.toFixed(2).replace('.',',')+' €';
function toast(t,ms=3500){const el=$('toast');el.textContent=t;el.style.display='block';clearTimeout(el._t);el._t=setTimeout(()=>el.style.display='none',ms)}
async function api(url,dados){const r=await fetch(url,dados===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(dados)});const j=await r.json();if(!r.ok||j.erro)throw new Error(j.erro||'erro');return j}
async function acao(url,dados,ok){try{const j=await api(url,dados);toast(j.mensagem||ok||'Feito ✅');carregar()}catch(e){toast('❌ '+e.message,6000)}}
const GRUPOS={inicio:[['inicio','Resumo'],['notas','Notas']],pub:[['adicionar','Adicionar links'],['fila','Fila'],['publicadas','Publicadas']],cresc:[['cresc','Membros e site'],['redes','Redes sociais'],['marketing','Marketing']],conf:[['integracoes','Ligações'],['definicoes','Publicação'],['subs','Custos'],['diagnostico','Diagnóstico']]};
function grupoDe(sec){return Object.keys(GRUPOS).find(g=>GRUPOS[g].some(x=>x[0]===sec))||'inicio'}
function mostrar(sec){const g=grupoDe(sec);document.querySelectorAll('nav button[data-g]').forEach(x=>x.classList.toggle('on',x.dataset.g===g));
$('subtabs').innerHTML=GRUPOS[g].length>1?GRUPOS[g].map(([id,n])=>`<button class="${id===sec?'on':''}" onclick="mostrar('${id}')">${n}</button>`).join(''):'';
document.querySelectorAll('.sec').forEach(s=>s.classList.toggle('on',s.id==='s-'+sec));
if(sec==='diagnostico')diagnostico();if(sec==='cresc')crescimento().catch(e=>toast('❌ '+e.message));window.scrollTo(0,0)}
document.querySelectorAll('nav button[data-g]').forEach(b=>b.onclick=()=>mostrar(GRUPOS[b.dataset.g][0][0]));
mostrar('inicio');

function barras(el,pares,cor){const max=Math.max(1,...pares.map(p=>p[1]));const w=100/pares.length;
  el.innerHTML='<svg viewBox="0 0 100 46" style="width:100%;height:150px">'+pares.map((p,i)=>{const h=p[1]/max*34;return `<rect x="${i*w+w*.18}" y="${38-h}" width="${w*.64}" height="${h}" rx="1" fill="${cor}"><title>${esc(p[0])}: ${p[1]}</title></rect><text x="${i*w+w/2}" y="44.5" font-size="3.2" fill="#8e95a7" text-anchor="middle">${esc(p[0])}</text><text x="${i*w+w/2}" y="${36-h}" font-size="3.4" fill="#e9ebf1" text-anchor="middle">${p[1]||''}</text>`}).join('')+'</svg>'}
function linha(el,pts){if(pts.length<2){el.innerHTML='<p class="mu">Os números aparecem aqui a partir do 2.º dia (o bot regista todas as noites).</p>';return}
  const v=pts.map(p=>p[1]),mn=Math.min(...v),mx=Math.max(...v),r=Math.max(1,mx-mn);const xy=pts.map((p,i)=>[i/(pts.length-1)*96+2,36-(p[1]-mn)/r*30]);
  el.innerHTML=`<svg viewBox="0 0 100 46" style="width:100%;height:150px"><polyline fill="none" stroke="#ffcc00" stroke-width=".8" points="${xy.map(a=>a.join(',')).join(' ')}"/>${xy.map((a,i)=>`<circle cx="${a[0]}" cy="${a[1]}" r=".9" fill="#ffcc00"><title>${esc(pts[i][0])}: ${pts[i][1]}</title></circle>`).join('')}<text x="2" y="44" font-size="3.2" fill="#8e95a7">${esc(pts[0][0])}: ${v[0]}</text><text x="98" y="44" font-size="3.2" fill="#8e95a7" text-anchor="end">${esc(pts.at(-1)[0])}: ${v.at(-1)}</text></svg>`}

function preencher(){const a=E.ajustes;
  for(const k of ['minutos_entre_posts','horario_ativo','nao_repetir_dias','top10_hora','desconto_minimo','estilo_imagem','estilo_texto','fb_por_dia','fb_nota_min','ig_por_dia','ig_nota_min','stories_por_dia'])if(document.activeElement!==$(k))$(k).value=a[k];
  if(document.activeElement!==$('palavras_bloqueadas'))$('palavras_bloqueadas').value=a.palavras_bloqueadas.join(', ');
  for(const k of ['urgencia','botao_comparar','top10_ativo','ali_ativa','amazon_ativa'])$(k).checked=!!a[k];
  for(const r of ['telegram','facebook','instagram'])$('r_'+r).checked=a.redes.includes(r);
  for(const [k,v] of Object.entries(E.integracoes)){const el=$(k);if(!el)continue;if(el.type==='password'){el.placeholder=v.definido?'configurado '+v.valor+' (escreve para trocar)':''}else if(document.activeElement!==el&&!el.dataset.mexido){el.value=v.valor}}
  if(document.activeElement!==$('metaApp'))$('metaApp').value=E.meta_app_id||'';}

function render(){
  $('dBot').classList.toggle('ok',E.bot_ligado);$('tBot').textContent=E.bot_ligado?'Bot ligado':'Bot desligado';
  $('tPausa').textContent=E.ajustes.pausado?'⏸ Pausado':'▶️ A publicar';$('bPausa').textContent=E.ajustes.pausado?'▶️ Retomar':'⏸ Pausar';
  $('nFila').textContent=E.fila.length;
  const h=E.hoje,s=E.semana;$('kHoje').textContent=h.telegram;
  const m=E.metricas.at(-1)||{};$('kMembros').textContent=m.tg??'–';$('kSeg').textContent=(m.fb??'–')+' · '+(m.ig??'–');
  $('resumo').textContent=!E.bot_ligado?'O bot do Telegram ainda não está ligado: vai a Integrações e cola o token.':(E.dono?'':'Manda /start ao @pechinchapt_bot no Telegram para ficares registado como dono. ')+`${E.fila.length} na fila · uma publicação a cada ${E.ajustes.minutos_entre_posts} min · última: ${E.ultima_pub?E.ultima_pub.slice(11,16):'ainda nenhuma'}`;
  barras($('grafDias'),Object.entries(E.por_dia).map(([d,n])=>[d.slice(8,10)+'/'+d.slice(5,7),n]),'#ffcc00');
  $('porRede').textContent=`Hoje: TG ${h.telegram} · FB ${h.facebook} · IG ${h.instagram}   |   7 dias: TG ${s.telegram} · FB ${s.facebook} · IG ${s.instagram}`;
  linha($('grafMembros'),E.metricas.filter(x=>x.tg!=null).map(x=>[x.dia.slice(8,10)+'/'+x.dia.slice(5,7),x.tg]));
  $('top10').innerHTML=E.top10.length?E.top10.map((t,i)=>`<div>${['🥇','🥈','🥉'][i]||(i+1)+'.'} ${esc(t.titulo.slice(0,60))} ${t.desconto?'<span class="tag am">-'+t.desconto+'%</span>':''}</div>`).join(''):'<p class="mu">Ainda não há publicações hoje.</p>';
  const ig=E.integracoes;$('tags').innerHTML=`<div>Telegram: <span class="tag">${esc(ig.AMAZON_TAG.valor||'pechinchapt-21')}</span></div><div>Facebook: <span class="tag">${esc(ig.AMAZON_TAG_FACEBOOK.valor||'(igual)')}</span></div><div>Instagram: <span class="tag">${esc(ig.AMAZON_TAG_INSTAGRAM.valor||'(igual)')}</span></div>`;
  $('filaSub').textContent=`Uma publicação a cada ${E.ajustes.minutos_entre_posts} min, horário ${E.ajustes.horario_ativo||'24 h'}.`;
  $('tFila').innerHTML=E.fila.length?E.fila.map(o=>`<tr><td>${o.sai_as}</td><td><a href="${esc(o.url)}" target="_blank" rel="noopener">${esc(o.titulo.slice(0,80))}</a></td><td>${o.preco?eur(o.preco):'<span class="tag no">sem preço</span>'} ${o.desconto?'<span class="tag am">-'+o.desconto+'%</span>':''}<div class="row" style="margin-top:4px;flex-wrap:nowrap"><input style="width:110px;padding:5px 8px" placeholder="27,96 71,16" id="pr${o.id}" onkeydown="if(event.key==='Enter')preco(${o.id})"><button class="btn" style="padding:5px 9px" onclick="preco(${o.id})">💶</button></div></td><td><span class="tag">${esc(o.origem)}</span></td><td class="row"><button class="btn" onclick="previa(${o.id})">👁</button><button class="btn p" onclick="acao('/api/fila/${o.id}/publicar',{},'Publicada')">Publicar já</button><button class="btn d" onclick="acao('/api/fila/${o.id}/tirar',{},'Tirada')">Tirar</button></td></tr>`).join(''):'<tr><td colspan="5" class="mu">A fila está vazia.</td></tr>';
  $('total').textContent=E.total;
  const tg=r=>r==='ok'?'ok':'no';
  $('tPub').innerHTML=E.publicadas.length?E.publicadas.map(p=>`<tr><td class="small">${esc(p.quando.slice(8,10)+'/'+p.quando.slice(5,7)+' '+p.quando.slice(11,16))}</td><td><a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.titulo.slice(0,80))}</a></td><td>${p.desconto?'-'+p.desconto+'%':''} ${eur(p.preco)}</td><td>${Object.entries(p.redes).map(([r,v])=>`<span class="tag ${tg(v)}" title="${esc(v)}">${r}</span>`).join(' ')}</td></tr>`).join(''):'<tr><td colspan="4" class="mu">Ainda nada publicado.</td></tr>';
  $('iTg').innerHTML=E.bot_ligado?'<span class="tag ok">ligado</span>':'<span class="tag no">desligado</span>';
  $('iDono').textContent=E.dono?'✅ Dono registado: só tu controlas o bot.':'Depois de ligar, manda /start ao bot no Telegram para ficares registado como dono.';
  $('iMeta').innerHTML=E.facebook.ligado?('<span class="tag ok">FB ligado</span> '+(E.instagram.ligado?'<span class="tag ok">IG ligado</span>':'<span class="tag no">IG não</span>')):'<span class="tag no">desligado</span>';
  $('iAli').innerHTML=E.integracoes.ALIEXPRESS_APP_KEY.definido?'<span class="tag ok">chaves guardadas</span>':'<span class="tag">por ligar</span>';
  $('lNotas').innerHTML=E.notas.slice().reverse().map(n=>`<div class="chk" style="${n.feita?'opacity:.45;text-decoration:line-through':''}"><input type="checkbox" ${n.feita?'checked disabled':''} onclick="acao('/api/notas/${n.id}/feita',{},'Feito ✅')"> ${esc(n.texto)}</div>`).join('')||'<p class="mu">Sem notas.</p>';
  const pz=E.prazo_amazon;$('prazo').innerHTML=pz.vendas>=3?`<span class="tag ok">✅ ${pz.vendas} vendas — conta confirmada</span>`:`<div class="kpi"><div class="n" style="color:${pz.dias<45?'#ff5c5c':'#ffcc00'}">${pz.dias} dias</div><div class="l">para fazer 3 vendas (até ${pz.limite.split('-').reverse().join('/')}) · tens ${pz.vendas}/3</div></div>`;if(document.activeElement!==$('vendasAmz'))$('vendasAmz').value=pz.vendas;
  $('storiesHoje').textContent=`Stories hoje: ${E.stories_hoje}/${E.ajustes.stories_por_dia}`;
  renderCanais();
  renderRedes();
  renderMarketing();
  renderEstrategia();
  renderSite();
  renderInicio();
  renderServidor();
  renderSubs();
  renderConvites();
  preencher();
}
function renderCliques(){const c=E.cliques;if(!c||!$('cliques'))return;const esc=t=>String(t).replace(/[&<>]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[m]));
$('cliques').innerHTML=`<div class="grid g5k" style="margin:4px 0 12px"><div class="card kpi"><div class="n">${c.hoje}</div><div class="l">cliques em promoções hoje</div></div><div class="card kpi"><div class="n">${c.hoje_anuncio}</div><div class="l">desses, vindos do anúncio</div></div><div class="card kpi"><div class="n">${c.telegram_hoje}</div><div class="l">cliques no botão Telegram</div></div><div class="card kpi"><div class="n">${c.telegram_anuncio_hoje}</div><div class="l">Telegram, vindos do anúncio</div></div></div>`
+(c.top.length?'<b>Mais clicados hoje</b><ol style="margin:6px 0 10px">'+c.top.map(p=>`<li>${esc(p.t)} — <b>${p.n}</b></li>`).join('')+'</ol>':'<p>Ainda sem cliques hoje.</p>')
+(c.dias.length?'<div style="font-size:13px;color:#667">Últimos dias: '+c.dias.map(d=>`${d.dia}: ${d.total} cliques (${d.anuncio} anúncio) · ${d.telegram} Telegram`).join(' &nbsp;|&nbsp; ')+'</div>':'')}
async function carregar(){const ae=document.activeElement;if(ae&&((ae.id&&(ae.id.startsWith('pr')||ae.id==='mkV30'))||ae.closest&&ae.closest('#mkMetas')))return;try{E=await api('/api/estado');render();try{renderCliques()}catch(_){}}catch(e){$('resumo').textContent='Não consigo falar com o bot. A janela preta está aberta?'}}
async function adicionar(){const b=$('bLinks');b.disabled=true;$('resLinks').innerHTML='<p class="mu">A tratar…</p>';
  try{const j=await api('/api/links',{texto:$('links').value});$('resLinks').innerHTML=j.resultados.map(r=>`<div class="msg ${r.ok?'ok':'no'}">${r.ok?'✅':'⛔'} ${esc(r.texto)}</div>`).join('');if(j.resultados.some(r=>r.ok))$('links').value='';carregar()}catch(e){$('resLinks').innerHTML=`<div class="msg no">❌ ${esc(e.message)}</div>`}b.disabled=false}
async function previa(id){try{const j=await api('/api/previa/'+id);$('pImg').src=j.imagem;$('pTg').textContent=j.telegram.replace(/<[^>]+>/g,'');$('pFb').textContent=j.facebook;$('cartaoPrev').style.display='block';$('cartaoPrev').scrollIntoView({behavior:'smooth'})}catch(e){toast('❌ '+e.message)}}
async function guardar(chaves){const d={};for(const k of chaves){const v=$(k).value.trim();if(v)d[k]=v}
  if(!Object.keys(d).length){toast('Escreve primeiro o valor');return}
  try{const j=await api('/api/integracoes',d);chaves.forEach(k=>$(k).value='');if(j.reinicia){toast('Guardado ✅ O bot vai reiniciar (cerca de 10 s)…',9000);setTimeout(carregar,9000)}else{toast('Guardado ✅');carregar()}}catch(e){toast('❌ '+e.message,6000)}}
async function ligarMeta(){try{const j=await api('/api/meta',{app_id:$('metaApp').value,app_secret:$('metaSecret').value,token:$('metaToken').value});$('metaSecret').value='';$('metaToken').value='';toast(`✅ Ligado: ${j.pagina}${j.instagram?' + Instagram @'+j.instagram:' (sem Instagram ligado à página)'}`,8000);carregar()}catch(e){toast('❌ '+e.message,8000)}}
function guardarAjustes(){const redes=['telegram','facebook','instagram'].filter(r=>$('r_'+r).checked);
  const d={redes,minutos_entre_posts:+$('minutos_entre_posts').value,horario_ativo:$('horario_ativo').value.trim(),nao_repetir_dias:+$('nao_repetir_dias').value,top10_hora:$('top10_hora').value.trim()||'21:30',desconto_minimo:+$('desconto_minimo').value,palavras_bloqueadas:$('palavras_bloqueadas').value,estilo_imagem:$('estilo_imagem').value,estilo_texto:$('estilo_texto').value,fb_por_dia:+$('fb_por_dia').value,fb_nota_min:+$('fb_nota_min').value,ig_por_dia:+$('ig_por_dia').value,ig_nota_min:+$('ig_nota_min').value,stories_por_dia:+$('stories_por_dia').value};
  for(const k of ['urgencia','botao_comparar','top10_ativo','ali_ativa','amazon_ativa'])d[k]=$(k).checked;acao('/api/ajustes',d,'Definições guardadas ✅')}
async function preco(id){const v=$('pr'+id).value.trim();if(!v)return;try{await api('/api/fila/'+id+'/preco',{texto:v});toast('Preço atualizado ✅');carregar()}catch(e){toast('❌ '+e.message)}}

function renderCanais(){const c=E.canais;$('iCan').innerHTML=c.ligado?'<span class="tag ok">a ler '+c.canais.length+' canais</span>':(c.configurado?'<span class="tag no">sessão por iniciar</span>':'<span class="tag">por ligar</span>');
  $('canLogin').style.display=c.ligado?'none':'grid';$('canLigado').style.display=c.ligado?'block':'none';
  if(c.ligado){$('canConta').textContent='✅ '+(c.conta||'ligado');if(document.activeElement!==$('canMax'))$('canMax').value=c.max_hora;if(document.activeElement!==$('canDesc'))$('canDesc').value=c.desconto_min;$('canAtivo').checked=c.ativo;$('canStats').textContent=`Desde o arranque: ${c.vistas} promoções da Amazon vistas, ${c.aceites} postas na fila.`}
  if(c.erro&&!c.ligado&&c.configurado)$('canStats').textContent=c.erro}
async function canCodigo(){try{const j=await api('/api/canais/codigo',{api_id:$('canId').value,api_hash:$('canHash').value,telefone:$('canTel').value});if(j.ja_ligado){toast('Já estava ligado ✅');carregar();return}
  $('canPasso2').style.display='block';$('canEntrar').style.display='flex';toast('Código enviado para o teu Telegram 📩',6000)}catch(e){toast('❌ '+e.message,8000)}}
async function canEntrar(){try{const j=await api('/api/canais/entrar',{codigo:$('canCod').value,palavra_passe:$('canPw').value});if(j.precisa_palavra_passe){$('canPasso3').style.display='block';$('canCod').value='';toast('Tens verificação em 2 passos: escreve a palavra-passe e carrega em Entrar',8000);return}
  $('canCod').value='';$('canPw').value='';toast('✅ Ligado: '+j.conta+'. Agora escolhe os canais.',7000);carregar();setTimeout(canLista,800)}catch(e){toast('❌ '+e.message,8000)}}
async function canLista(){$('canListaBox').innerHTML='<p class="mu">A carregar os teus canais…</p>';try{const j=await api('/api/canais/lista',{});
  $('canListaBox').innerHTML='<div class="grid g2">'+j.canais.map(c=>`<div class="chk"><input type="checkbox" class="canSel" value="${c.id}" ${c.seguir?'checked':''}> ${esc(c.nome)}</div>`).join('')+'</div><div class="row" style="margin-top:8px"><button class="btn p" onclick="canGuardar()">Guardar canais</button></div>'}catch(e){$('canListaBox').innerHTML='❌ '+esc(e.message)}}
function canGuardar(){const d={canais_ativo:$('canAtivo').checked,canais_max_hora:+$('canMax').value||6,canais_desconto_min:+$('canDesc').value||0};const sel=[...document.querySelectorAll('.canSel')];if(sel.length)d.canais_seguir=sel.filter(x=>x.checked).map(x=>x.value);acao('/api/ajustes',d,'Canais guardados ✅')}

const NOMES={telegram:'✈️ Telegram',facebook:'📘 Facebook',instagram:'📸 Instagram'},CL={telegram:'tg',facebook:'fb',instagram:'ig'};
function n0(v){return v==null?'–':(typeof v==='number'?v.toLocaleString('pt-PT'):v)}
function renderRedes(){const R=E.redes||{};$('redesSub').textContent=R.atualizado?`Engajamento de cada rede, últimos 7 dias · atualizado ${R.atualizado.slice(8,10)}/${R.atualizado.slice(5,7)} às ${R.atualizado.slice(11,16)}`:'Ainda sem dados: carrega em "Atualizar métricas agora".';
  const redes=['telegram','facebook','instagram'];
  $('redesComp').innerHTML='<table><thead><tr><th></th><th>Seguidores</th><th>Posts (7d)</th><th>Interações (7d)</th><th>Média/post</th><th>Engajamento</th><th>Alcance médio</th></tr></thead><tbody>'+redes.map(r=>{const x=R[r]||{};if(!x.ligado)return `<tr><td>${NOMES[r]}</td><td colspan="6" class="mu">${x.erro?esc(x.erro.slice(0,90)):'não ligado'}</td></tr>`;
    return `<tr><td>${NOMES[r]}</td><td><b>${n0(x.seguidores)}</b></td><td>${n0(x.posts_7d)}</td><td>${n0(x.interacoes_7d)}</td><td>${n0(x.media_interacoes)}</td><td>${x.taxa_engajamento!=null?x.taxa_engajamento+'%':'–'}</td><td>${x.media_alcance!=null?n0(x.media_alcance)+' views':'–'}</td></tr>`}).join('')+'</tbody></table><p class="small mu">Engajamento = interações médias por post ÷ alcance (Telegram: visualizações) ou ÷ seguidores (Facebook/Instagram). Acima de 3% é bom; acima de 6% é excelente.</p>';
  $('redesCards').innerHTML=redes.map(r=>{const x=R[r]||{};if(!x.ligado)return '';const tg=r==='telegram';
    const kp=[[x.seguidores,'seguidores'],[x.posts_7d,'posts 7 dias'],[tg?x.alcance_7d:x.interacoes_7d,tg?'visualizações 7 dias':'interações 7 dias'],[tg?x.media_alcance:x.media_interacoes,tg?'views por post':'interações por post'],[x.taxa_engajamento!=null?x.taxa_engajamento+'%':'–','engajamento']];
    const horas=(x.melhores_horas||[]).map(h=>`<span class="tag am">${String(h[0]).padStart(2,'0')}h</span>`).join(' ')||'<span class="mu">ainda sem dados</span>';
    const top=(x.top||[]).map(p=>`<tr><td class="small">${esc(p.quando.slice(8,10)+'/'+p.quando.slice(5,7)+' '+p.quando.slice(11,16))}</td><td>${p.link?`<a href="${esc(p.link)}" target="_blank" rel="noopener">${esc(p.texto)}</a>`:esc(p.texto)}</td><td class="small">${tg?`👁 ${n0(p.views)} · ↗ ${n0(p.partilhas)} · ❤️ ${n0(p.reacoes)}`:r==='facebook'?`❤️ ${n0(p.reacoes)} · 💬 ${n0(p.comentarios)} · ↗ ${n0(p.partilhas)}`:`❤️ ${n0(p.gostos)} · 💬 ${n0(p.comentarios)}`}</td></tr>`).join('')||'<tr><td class="mu">Sem posts ainda.</td></tr>';
    return `<div class="card net ${CL[r]}"><h2>${NOMES[r]} ${x.nome?'<span class="mu small">'+esc(x.nome)+'</span>':''}</h2>${x.aviso?`<p class="small" style="color:var(--am)">${esc(x.aviso)}</p>`:''}
      <div class="grid g5">${kp.map(k=>`<div class="mini"><div class="n">${n0(k[0])}</div><div class="l">${k[1]}</div></div>`).join('')}</div>
      <div class="grid g2" style="margin-top:12px"><div><div class="small mu">${tg?'Visualizações':'Interações'} por dia</div><div id="gr_${r}"></div></div><div><div class="small mu" style="margin-bottom:6px">Melhores horas</div>${horas}${r==='instagram'?`<p class="small mu">Stories hoje: ${x.stories_hoje||0}</p>`:''}</div></div>
      <h2 style="margin-top:12px">Top posts</h2><table><tbody>${top}</tbody></table></div>`}).join('');
  for(const r of redes){const x=R[r]||{};const el=$('gr_'+r);if(el&&x.por_dia)barras(el,Object.entries(x.por_dia).map(([d,n])=>[d.slice(8,10)+'/'+d.slice(5,7),n]),r==='telegram'?'#2aabee':r==='facebook'?'#1877f2':'#e1306c')}
  const hs=(R.telegram&&R.telegram.melhores_horas)||[];
  $('mkHoras').innerHTML=(hs.length?`<p>Pelas tuas visualizações no Telegram, as melhores horas são: ${hs.map(h=>`<b>${String(h[0]).padStart(2,'0')}h</b>`).join(', ')}.</p>`:'')+'<p>Em Portugal, em geral: <b>12h–14h</b> (almoço), <b>18h–19h</b> (saída do trabalho) e <b>21h–23h</b> (sofá). As stories saem às 11:30, 13:30, 18:30 e 21:00.</p><p>No Facebook e no Instagram, 1 post forte à hora de almoço e 1 à noite valem mais do que 10 espalhados.</p>'}
async function atualizarRedes(){const b=$('bRedes');b.disabled=true;b.textContent='A recolher…';try{await api('/api/redes/atualizar',{});toast('Métricas atualizadas ✅');await carregar()}catch(e){toast('❌ '+e.message,7000)}b.disabled=false;b.textContent='Atualizar métricas agora'}
function renderMarketing(){const M=E.marketing;if(!M)return;$('mkSemana').textContent=M.semana;const p=M.progresso;$('mkProg').textContent=`${p.feitas}/${p.total} feitas`;$('mkBarra').style.width=(p.total?100*p.feitas/p.total:0)+'%';
  $('mkCal').innerHTML=M.calendario.map(d=>`<div class="dia ${d.n===M.hoje?'hoje':''}"><h3>${d.dia}${d.n===M.hoje?' · hoje':''}</h3>${d.tarefas.map(t=>`<div class="tk ${t.feita?'ok':''}" title="${esc(t.nota||'')}"><input type="checkbox" ${t.feita?'checked':''} onchange="mkMarcar(${t.id},${d.n},this.checked)"><span>${t.diaria?'🔁 ':''}${esc(t.titulo)} <span class="mu">· ${esc(t.rede)}</span></span>${t.diaria?'':`<button class="x" title="Apagar" onclick="if(confirm('Apagar esta tarefa do calendário?'))acao('/api/mk/apagar',{id:${t.id}},'Apagada')">×</button>`}</div>`).join('')}</div>`).join('');
  $('mkMetas').innerHTML=M.metas.map(m=>{const a=m.atual??0,pc=Math.min(100,m.alvo?100*a/m.alvo:0),ev=m.semana_passada!=null&&m.atual!=null?` <span class="mu small">(${m.atual-m.semana_passada>=0?'+':''}${m.atual-m.semana_passada} esta semana)</span>`:'';
    return `<div style="margin:10px 0"><div class="row" style="justify-content:space-between"><span>${esc(m.nome)}${ev}</span><span><b>${n0(m.atual)}</b> / <input type="number" value="${m.alvo}" style="width:80px;padding:4px 6px" onchange="acao('/api/mk/meta',{chave:'${m.chave}',alvo:+this.value},'Meta guardada')"></span></div><div class="barra" style="margin-top:6px"><i style="width:${pc}%"></i></div></div>`}).join('');
  const membros=(M.metas.find(m=>m.chave==='membros_tg')||{}).atual||0;
  const fases=[[0,100,'Fase 1 · Arranque (0 → 100 membros)','Convidar contactos, partilhar em grupos de promoções, mensagem fixada e Top 10 todos os dias. Objetivo: as primeiras vendas e as 3 vendas obrigatórias da Amazon.'],
    [100,1000,'Fase 2 · Tração (100 → 1000)','Reels 2–3x por semana, stories diárias com link, pedir partilhas, parcerias com páginas pequenas de poupança. Ligar a API da Amazon assim que houver 10 vendas.'],
    [1000,1e9,'Fase 3 · Escala (1000+)','Promoções exclusivas e cupões próprios, mais lojas (AliExpress, Worten…), um site/blog com o Top da semana, e talvez anúncios para o canal (nunca links diretos da Amazon).']];
  if($('mkFases'))$('mkFases').innerHTML=fases.map(f=>`<div class="fase ${membros>=f[0]&&membros<f[1]?'on':''}"><b>${f[2]}</b>${membros>=f[0]&&membros<f[1]?' <span class="tag am">estás aqui</span>':''}<div class="small mu">${f[3]}</div></div>`).join('');
  $('mkIdeias').innerHTML=M.ideias.map(i=>`<div class="tk"><span>💡 ${esc(i.texto)}</span><button class="x" onclick="acao('/api/mk/apagar_ideia',{id:${i.id}},'Apagada')">×</button></div>`).join('')||'<p class="mu small">Sem ideias guardadas.</p>'}
async function mkMarcar(t,d,f){try{await api('/api/mk/marcar',{tarefa:t,dia:d,feita:f});carregar()}catch(e){toast('❌ '+e.message)}}
function mkNova(){acao('/api/mk/tarefa',{dia:+$('mkDia').value,rede:$('mkRede').value,titulo:$('mkTit').value,nota:$('mkNota').value},'Tarefa juntada ✅');$('mkTit').value='';$('mkNota').value=''}
function mkIdeia(){const t=$('mkIdeia').value.trim();if(!t)return;$('mkIdeia').value='';acao('/api/mk/ideia',{texto:t},'Ideia guardada 💡')}

function dmy(d){return d.split('-').reverse().join('/')}
function renderEstrategia(){const M=E.marketing;if(!M||!M.marcos)return;const abertos=new Set([...document.querySelectorAll('#mkMarcos details')].filter(d=>d.open).map(d=>+d.dataset.alvo));const primeira=!document.querySelector('#mkMarcos details');$('mkRitmo').textContent=M.ritmo_membros_dia!=null?`· a crescer ${M.ritmo_membros_dia} membros/dia`:'';
  const atual=(M.metas.find(m=>m.chave==='membros_tg')||{}).atual||0;
  $('mkMarcos').innerHTML=M.marcos.map(m=>{const pc=Math.min(100,100*atual/m.alvo);const st=m.feito?'<span class="tag ok">✅ conseguido</span>':m.ativo?(m.em_dia===true?'<span class="tag ok">em dia</span>':m.em_dia===false?'<span class="tag no">atrasado</span>':'<span class="tag am">a decorrer</span>'):'<span class="tag">próxima</span>';
    return `<details data-alvo="${m.alvo}" ${(primeira?m.ativo:abertos.has(m.alvo))?'open':''} style="margin:8px 0;${m.ativo?'':'opacity:'+(m.feito?.55:.8)}"><summary style="cursor:pointer;list-style:none"><div class="row" style="justify-content:space-between"><b>${m.alvo.toLocaleString('pt-PT')} membros</b><span class="small">até ${dmy(m.prazo)} ${st}</span></div><div class="barra" style="margin-top:6px"><i style="width:${pc}%"></i></div></summary>
    <div class="small" style="margin:8px 0 4px"><span class="mu">Foco:</span> ${esc(m.foco)} · <span class="mu">Ganho estimado:</span> ${esc(m.ganho)}${m.por_dia!=null&&!m.feito?` · <span class="mu">Precisas de</span> <b>+${m.por_dia}/dia</b>`:''}${m.previsto?` · <span class="mu">Ao ritmo atual:</span> ${dmy(m.previsto)}`:''}</div><ul class="lista small">${m.acoes.map(a=>`<li>${esc(a)}</li>`).join('')}</ul></details>`}).join('');
  const x=M.missao,pv=Math.min(100,10*x.vendas);
  $('mkMissao').innerHTML=`<div class="kpi"><div class="n" style="color:${x.vendas>=10?'#2ecc71':'#ffcc00'}">${x.vendas}/10</div><div class="l">vendas qualificadas · faltam ${Math.max(0,x.dias)} dias (até ${dmy(x.prazo)})</div></div><div class="barra" style="margin:8px 0"><i style="width:${pv}%"></i></div>
    <div class="row small"><span>Vendas nos últimos 30 dias (relatório da Amazon):</span><input id="mkV30" type="number" min="0" value="${x.vendas}" style="width:80px;padding:4px 6px"><button class="btn" style="padding:5px 10px" onclick="acao('/api/mk/vendas30',{n:+$('mkV30').value},'Guardado ✅')">Guardar</button></div>
    <p class="small mu">Com 8% dos cliques a comprar, bastam ~125 cliques no mês (4–5 por dia). Compras tuas nos teus links não contam e podem fechar a conta.</p>
    ${x.itens.map(t=>`<div class="tk ${t.feito?'ok':''}"><input type="checkbox" ${t.feito?'checked':''} onchange="acao('/api/mk/missao',{i:${t.i},feito:this.checked},null)"><span>${esc(t.texto)}</span></div>`).join('')}`}

function renderSite(){const S=E.site||{};$('iSite').innerHTML=S.ligado?'<span class="tag ok">ligado</span>':'<span class="tag">por ligar</span>';$('siteForm').style.display=S.ligado?'none':'block';$('siteOk').style.display=S.ligado?'block':'none';
  if(S.ligado){$('siteUrl').href=S.url;$('siteUrl').textContent=S.url;$('siteUlt').textContent=S.ultima?'· atualizado '+S.ultima.slice(11,16):''}
  $('iHc').innerHTML=E.healthcheck?'<span class="tag ok">ligado</span>':'<span class="tag">por ligar</span>'}
async function siteLigar(){try{const j=await api('/api/site/ligar',{token:$('siteToken').value});$('siteToken').value='';toast('✅ Site criado: '+j.url,9000);carregar()}catch(e){toast('❌ '+e.message,8000)}}


const CORES=['#ffcc00','#4aa3ff','#2ecc71','#ff8a4c','#b37dff','#ff5c8a','#3dd9c5','#8e95a7'];let CRD=30,CH={};
function crFmt(d){return d.slice(8,10)+'/'+d.slice(5,7)}
function crChart(id,cfg){if(CH[id])CH[id].destroy();CH[id]=new Chart(document.getElementById(id),cfg)}
async function crescimento(){if(!window.Chart){await new Promise((ok,er)=>{const s=document.createElement('script');s.src='https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js';s.onload=ok;s.onerror=er;document.head.appendChild(s)})}
const d=await api('/api/crescimento?dias='+CRD),k=d.kpi,lb=d.datas.map(crFmt);
$('crM').textContent=k.membros??'–';$('crE').textContent='+'+k.entradas7;$('crS').textContent='−'+k.saidas7;$('crC').textContent=k.cliques7;
$('crT').textContent=k.conversao_site==null?'–':k.conversao_site+'%';$('crTs').textContent=k.tg7?`(${k.tg7} cliques no botão)`:'(sem cliques ainda)';
Chart.defaults.color='#8e95a7';Chart.defaults.borderColor='#2a2f3d';Chart.defaults.font.family='Inter,system-ui,sans-serif';
const base={responsive:true,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},plugins:{legend:{labels:{boxWidth:10,boxHeight:10,useBorderRadius:true,borderRadius:3}},tooltip:{backgroundColor:'#1f2330',borderColor:'#2a2f3d',borderWidth:1,padding:10}},scales:{x:{grid:{display:false},ticks:{maxTicksLimit:10}},y:{beginAtZero:true,ticks:{precision:0}}}};
const g=document.getElementById('chM').getContext('2d'),gr=g.createLinearGradient(0,0,0,250);gr.addColorStop(0,'rgba(255,204,0,.35)');gr.addColorStop(1,'rgba(255,204,0,0)');
crChart('chM',{type:'line',data:{labels:lb,datasets:[{label:'Membros',data:d.membros,borderColor:'#ffcc00',backgroundColor:gr,fill:true,tension:.3,pointRadius:0,pointHoverRadius:4,spanGaps:true}]},options:{...base,plugins:{...base.plugins,legend:{display:false}}}});
const orig=Object.entries(d.por_origem).sort((a,b)=>b[1].reduce((x,y)=>x+y,0)-a[1].reduce((x,y)=>x+y,0));
crChart('chE',{type:'bar',data:{labels:lb,datasets:[...orig.map(([n,v],i)=>({label:n,data:v,backgroundColor:CORES[i%8],borderRadius:3,stack:'e'})),{label:'Saídas',data:d.saidas.map(x=>-x),backgroundColor:'#ff5c5c55',borderRadius:3,stack:'e'}]},options:{...base,scales:{...base.scales,x:{...base.scales.x,stacked:true},y:{...base.scales.y,stacked:true,beginAtZero:true}}}});
const tot=orig.map(([n,v])=>[n,v.reduce((x,y)=>x+y,0)]).filter(x=>x[1]>0);
crChart('chO',{type:'doughnut',data:{labels:tot.length?tot.map(x=>x[0]):['Sem entradas no período'],datasets:[{data:tot.length?tot.map(x=>x[1]):[1],backgroundColor:tot.length?tot.map((_,i)=>CORES[orig.findIndex(o=>o[0]===tot[i][0])%8]):['#2a2f3d'],borderWidth:0}]},options:{responsive:true,maintainAspectRatio:false,cutout:'68%',plugins:{legend:{position:'bottom',labels:{boxWidth:10,boxHeight:10}},tooltip:{enabled:!!tot.length}}}});
crChart('chC',{data:{labels:lb,datasets:[{type:'bar',label:'Visitas',data:d.cliques.visitas,backgroundColor:'#3a4152',borderRadius:3},{type:'bar',label:'Cliques em promoções',data:d.cliques.produtos,backgroundColor:'#4aa3ff',borderRadius:3},{type:'bar',label:'Botão Telegram',data:d.cliques.telegram,backgroundColor:'#2ecc71',borderRadius:3},{type:'line',label:'Vindos do anúncio',data:d.cliques.anuncio,borderColor:'#ffcc00',pointRadius:0,tension:.3}]},options:base});
const K=d.concorrencia||[],vr=v=>v==null?'<span class="mu">–</span>':`<span style="color:${v>0?'var(--vd)':v<0?'var(--vm)':'var(--mu)'}">${v>0?'+':''}${v.toLocaleString('pt-PT')}</span>`;
$('crK').innerHTML=K.length?K.map((k,i)=>`<tr><td><span class="dot" style="background:${CORES[i%8]}"></span>${crEsc(k.nome)}${k.seguido?' <span class="mu small">· lido pelo bot</span>':''}</td><td><b>${k.membros.toLocaleString('pt-PT')}</b></td><td>${vr(k.d1)}</td><td>${vr(k.d7)}</td><td>${vr(k.d30)}</td></tr>`).join(''):'<tr><td colspan="5">A primeira medição aparece até 1 hora depois de o bot arrancar.</td></tr>';
crChart('chK',{type:'line',data:{labels:lb,datasets:K.slice(0,8).map((k,i)=>({label:k.nome,data:k.serie,borderColor:CORES[i%8],backgroundColor:CORES[i%8],tension:.3,pointRadius:2,spanGaps:true}))},options:{...base,scales:{...base.scales,y:{beginAtZero:false,ticks:{callback:v=>v.toLocaleString('pt-PT')}}}}});
const cor=Object.fromEntries(orig.map(([n],i)=>[n,CORES[i%8]]));
$('crL').innerHTML=d.links.map(l=>`<tr><td><span class="dot" style="background:${cor[l.nome]||'#2a2f3d'}"></span>${crEsc(l.nome)}</td><td>${l.hoje}</td><td>${l.semana}</td><td><b>${l.entradas}</b></td><td>${l.saidas}</td><td>${l.liquido}</td><td>${l.retencao==null?'–':l.retencao+'%'}</td></tr>`).join('')||'<tr><td colspan="7">Ainda sem links de convite.</td></tr>';
const fun=(f,c)=>{const et=[['Visitas ao site',f.visitas],['Carregaram numa promoção',f.promocoes],['Carregaram no botão Telegram',f.telegram],['Entraram no canal',f.membros]],m=Math.max(1,f.visitas);
return et.map(([n,v],i)=>`<div class="fl"><div class="t">${n}<b>${v}${i&&et[0][1]?` <span>· ${Math.round(100*v/et[0][1])}%</span>`:''}</b></div><div class="b"><i style="width:${Math.max(v?3:0,100*v/m)}%;background:${c};opacity:${1-i*.18}"></i></div></div>`).join('')};
$('crFa').innerHTML=fun(d.funil.anuncio,'#ffcc00');$('crFo').innerHTML=fun(d.funil.outros,'#4aa3ff');$('crFp').textContent='· últimos '+CRD+' dias';
$('crP').innerHTML=d.top.length?'<ol style="margin:0;padding-left:18px">'+d.top.map(p=>`<li style="margin:4px 0">${crEsc(p.t)} — <b>${p.n}</b> cliques</li>`).join('')+'</ol>':'Ainda sem cliques hoje.'}
document.querySelectorAll('#crDias button').forEach(b=>b.onclick=()=>{document.querySelectorAll('#crDias button').forEach(x=>x.classList.toggle('on',x===b));CRD=+b.dataset.d;crescimento().catch(e=>toast('❌ '+e.message))});
setInterval(()=>{if(document.getElementById('s-cresc').classList.contains('on'))crescimento().catch(()=>{})},60000);
function crEsc(t){return String(t??'').replace(/[&<>"]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]))}
function ir(sec){mostrar(sec)}
const _accFeito={};
function acordeao(sec){const el=$('s-'+sec);if(!el)return;el.querySelectorAll(':scope .card').forEach((c,i)=>{if(c.dataset.acc)return;const h=c.querySelector(':scope>h2');if(!h||c.classList.contains('kpi'))return;
  const corpo=document.createElement('div');corpo.className='corpo';while(h.nextSibling)corpo.appendChild(h.nextSibling);c.appendChild(corpo);c.classList.add('acc');c.dataset.acc=1;h.onclick=()=>c.classList.toggle('fechado')})}
function fecharLigados(){if(_accFeito.int)return;_accFeito.int=1;document.querySelectorAll('#s-integracoes .acc').forEach(c=>{if(c.querySelector('h2 .tag.ok')||!c.querySelector('h2 .tag'))c.classList.add('fechado')});
  document.querySelectorAll('#s-definicoes .acc').forEach((c,i)=>{if(i>0)c.classList.add('fechado')})}
function renderInicio(){const c=E.canais||{},S=E.site||{},R=E.redes||{};const pend=[];
  const chips=[[E.bot_ligado,'Bot do Telegram','integracoes'],[!E.ajustes.pausado,E.ajustes.pausado?'Pausado':'A publicar','inicio'],[c.ligado&&c.canais.length>0,c.ligado?`A ler ${c.canais.length} canais`:'Leitura de canais','integracoes'],
    [E.facebook.ligado,'Facebook','integracoes'],[E.instagram.ligado,'Instagram','integracoes'],[S.ligado,'Site','integracoes'],[E.healthcheck,'Alerta se parar','integracoes']];
  $('estadoGeral').innerHTML=chips.map(([ok,t,sec])=>`<span class="eg ${ok?'ok':''}" onclick="ir('${sec}')"><i></i>${esc(t)}</span>`).join('');
  if(!E.bot_ligado)pend.push(['Liga o bot do Telegram (token)','integracoes']);
  if(E.bot_ligado&&!E.dono)pend.push(['Manda /start ao @pechinchapt_bot para ficares registado como dono',null]);
  if(E.ajustes.pausado)pend.push(['O bot está em pausa — nada está a ser publicado','pausa']);
  if(!dentroHorario())pend.push([`Fora do horário (${E.ajustes.horario_ativo}) — as promoções esperam na fila`,'definicoes']);
  if(!c.ligado)pend.push(['Liga a leitura automática de canais','integracoes']);else if(!c.canais.length)pend.push(['Escolhe os canais de promoções a seguir','integracoes']);
  if(!E.facebook.ligado||!E.instagram.ligado)pend.push(['Liga o Facebook e o Instagram','integracoes']);
  if(!S.ligado)pend.push(['Cria o site automático (precisas de um token do GitHub)','integracoes']);
  if(!E.healthcheck)pend.push(['Liga o alerta se o bot parar (importante antes de viajar)','integracoes']);
  const hoje=(E.marketing&&E.marketing.calendario[E.marketing.hoje].tarefas.filter(t=>!t.feita).length)||0;if(hoje)pend.push([`${hoje} tarefa${hoje>1?'s':''} de marketing por fazer hoje`,'marketing']);
  const errosHoje=E.erros.filter(x=>x.quando.slice(0,10)===E.agora.slice(0,10));if(errosHoje.length)pend.push([`${errosHoje.length} erro${errosHoje.length>1?'s':''} hoje (último: ${errosHoje[0].rede} — ${errosHoje[0].mensagem.slice(0,60)})`,'diagnostico']);
  $('cAtencao').style.display=pend.length?'block':'none';
  $('atencao').innerHTML=pend.map(([t,sec])=>`<div class="at"><span>${esc(t)}</span>${sec==='pausa'?'<button class="btn p" onclick="pausa()">Retomar</button>':sec?`<button class="btn" onclick="ir('${sec}')">Resolver →</button>`:''}</div>`).join('');
  const nInt=[!E.bot_ligado,!c.ligado,!E.facebook.ligado,!E.instagram.ligado,!S.ligado,!E.healthcheck].filter(Boolean).length;$('nInt').style.display=nInt?'inline':'none';$('nInt').textContent=nInt;
  $('kFila').textContent=E.fila.length;const M=E.marketing&&E.marketing.missao;$('kVendas').textContent=M?`${M.vendas}/10`:'–';
  const ev=(E.marketing&&(E.marketing.metas.find(m=>m.chave==='membros_tg')||{}));$('kMembrosEv').textContent=ev&&ev.semana_passada!=null&&ev.atual!=null?`(${ev.atual-ev.semana_passada>=0?'+':''}${ev.atual-ev.semana_passada} na semana)`:'';
  $('bPausaTopo').textContent=E.ajustes.pausado?'▶️ Retomar':'⏸ Pausar';$('bPausaTopo').classList.toggle('p',E.ajustes.pausado);
  $('storiesHoje').textContent=`Stories hoje: ${E.stories_hoje}/${E.ajustes.stories_por_dia}`;
  fecharLigados()}
function dentroHorario(){const h=E.ajustes.horario_ativo;if(!h)return true;const m=h.match(/(\d+):(\d+)-(\d+):(\d+)/);if(!m)return true;const t=+E.agora.slice(11,13)*60+ +E.agora.slice(14,16),a=+m[1]*60+ +m[2],b=+m[3]*60+ +m[4];return a<=b?(t>=a&&t<b):(t>=a||t<b)}

function renderSubs(){const S=E.subscricoes;if(!S)return;$('subMes').textContent=eur(S.por_mes);$('subAno').textContent=eur(S.por_ano);$('subUni').textContent=eur(S.unicos);
  const tagE={ativa:'<span class="tag ok">ativa</span>',planeada:'<span class="tag am">planeada</span>',cancelada:'<span class="tag no">cancelada</span>'};
  const dt=d=>d?d.slice(8,10)+'/'+d.slice(5,7)+'/'+d.slice(0,4):'';
  $('lSubs').innerHTML=S.itens.map(s=>`<div class="card subc ${esc(s.estado)}"><div class="info"><div style="font-weight:700">${esc(s.nome)} ${tagE[s.estado]||''}</div>
   <div class="mu small">${esc(s.para||'')}</div><div class="small" style="margin-top:4px">Desde ${dt(s.inicio)}${s.fim?' · até '+dt(s.fim):''}${s.proximo&&s.estado!=='cancelada'?' · próxima cobrança: '+dt(s.proximo):''}</div>
   ${s.como?`<div class="small mu" style="margin-top:4px">ℹ️ ${esc(s.como)}</div>`:''}</div>
   <div style="text-align:right"><div class="preco">${s.ciclo==='gratis'?'Grátis':eur(s.preco)}</div><div class="mu small">${esc(s.ciclo_txt)}</div></div>
   <div class="acoes" style="width:100%">${s.gerir?`<a class="btn" href="${esc(s.gerir)}" target="_blank" rel="noopener">Gerir ↗</a>`:''}
   ${s.estado!=='cancelada'&&s.cancelar?`<button class="btn d" onclick="cancelarSub('${s.id}')">Cancelar ↗</button>`:''}
   ${s.estado!=='cancelada'?`<button class="btn" onclick="if(confirm('Marcar como cancelada? (só muda a app — não cancela no serviço)'))acao('/api/subs/${s.id}/cancelada',{},'Marcada como cancelada')">Marcar cancelada</button>`:`<button class="btn" onclick="acao('/api/subs/${s.id}/ativa',{},'Reativada')">Reativar</button>`}
   <button class="btn" onclick="editarSub('${s.id}')">Editar</button><button class="btn d" onclick="if(confirm('Apagar da lista?'))acao('/api/subs/${s.id}/apagar',{},'Apagada')">🗑</button></div></div>`).join('')}
function cancelarSub(id){const s=E.subscricoes.itens.find(x=>x.id===id);if(!s)return;
  if(confirm(`Vou abrir a página para cancelar "${s.nome}".\n\nComo fazer: ${s.como||'segue os passos na página.'}\n\nDepois de cancelares lá, carrega em "Marcar cancelada".`))window.open(s.cancelar,'_blank','noopener')}
function editarSub(id){const s=E.subscricoes.itens.find(x=>x.id===id);if(!s)return;$('subFormTit').textContent='✏️ Editar: '+s.nome;$('subId').value=s.id;$('subNome').value=s.nome||'';$('subPara').value=s.para||'';$('subPreco').value=s.preco??'';$('subCiclo').value=s.ciclo||'mes';$('subIni').value=s.inicio||'';$('subEst').value=s.estado||'ativa';$('subGerir').value=s.gerir||'';$('subCanc').value=s.cancelar||'';$('subComo').value=s.como||'';$('subNome').scrollIntoView({behavior:'smooth',block:'center'})}
function limparSub(){$('subFormTit').textContent='➕ Juntar subscrição';['subId','subNome','subPara','subPreco','subIni','subGerir','subCanc','subComo'].forEach(i=>$(i).value='');$('subCiclo').value='mes';$('subEst').value='ativa'}
async function guardarSub(){const d={nome:$('subNome').value.trim(),para:$('subPara').value.trim(),preco:$('subPreco').value||0,ciclo:$('subCiclo').value,inicio:$('subIni').value,estado:$('subEst').value,gerir:$('subGerir').value.trim(),cancelar:$('subCanc').value.trim(),como:$('subComo').value.trim()};if($('subId').value)d.id=$('subId').value;await acao('/api/subs',d,'Guardado ✅');limparSub()}
function renderServidor(){const v=E.servidor||{};$('srvAtu').style.display=v.no_servidor?'block':'none';$('iSrv').innerHTML=v.no_servidor?'<span class="tag ok">estás no servidor</span>':'<span class="tag">no PC</span>'}
async function srvCodigo(){try{toast('A enviar o código…');const j=await api('/api/codigo/github',{});$('srvCmd').style.display='block';$('srvCmd').textContent=j.comando;toast(`✅ ${j.ficheiros} ficheiros em ${j.repo}. Copia o comando.`,9000)}catch(e){toast('❌ '+e.message,8000)}}
async function srvImportar(){const f=$('srvZip').files[0];if(!f){toast('Escolhe o .zip exportado no PC');return}if(!confirm('Importar estes dados e reiniciar o bot? As chaves atuais deste painel são substituídas.'))return;
  const b64=await new Promise(r=>{const fr=new FileReader();fr.onload=()=>r(fr.result.split(',')[1]);fr.readAsDataURL(f)});
  try{const j=await api('/api/importar',{zip:b64});toast(`✅ ${j.ficheiros} ficheiros importados. O bot vai reiniciar (10 s).`,9000);setTimeout(carregar,10000)}catch(e){toast('❌ '+e.message,8000)}}

function renderConvites(){const L=E.convites||[];$('tConv').innerHTML=L.length?L.map(x=>`<tr><td><b>${esc(x.nome)}</b></td><td>${x.link?`<code style="cursor:pointer" onclick="navigator.clipboard.writeText('${esc(x.link)}');toast('Link copiado 📋')">${esc(x.link)}</code>`:'<span class="mu">—</span>'}</td><td><b>${x.entradas}</b></td><td>${x.hoje}</td><td>${x.semana}</td><td>${x.saidas}</td><td>${x.liquido}${x.retencao!=null?` <span class="mu small">(${x.retencao}%)</span>`:''}</td></tr>`).join(''):'<tr><td colspan="7" class="mu">Ainda sem links. Carrega em "Criar os links recomendados".</td></tr>'}
function pausa(){acao('/api/ajustes',{pausado:!E.ajustes.pausado},E.ajustes.pausado?'▶️ A publicar':'⏸ Pausado')}
function novaNota(){const t=$('novaNota').value.trim();if(!t)return;$('novaNota').value='';acao('/api/notas',{texto:t},'Nota guardada')}
async function diagnostico(){$('lDiag').innerHTML='<span class="mu">A verificar…</span>';try{const l=await api('/api/diagnostico');$('lDiag').innerHTML=l.map(i=>`<div class="msg ${i.ok===true?'ok':i.ok===false?'no':''}">${i.ok===true?'✅':i.ok===false?'❌':'•'} ${esc(i.texto)}</div>`).join('')}catch(e){$('lDiag').innerHTML='❌ '+esc(e.message)}}
acordeao('integracoes');acordeao('definicoes');
carregar();setInterval(()=>{if(!document.hidden)carregar()},10000);
</script>
</body></html>
"""
