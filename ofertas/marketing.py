"""Marketing: calendário semanal de tarefas, metas e ideias (aba "Marketing").

As tarefas semanais repetem-se todas as semanas; marcar como feita vale só
para a semana atual. Na 1.ª vez cria um plano de partida que podes editar.
"""
import json
import sqlite3

from . import db
from .config import agora

DIAS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]

# (dia 0-6 ou -1 = todos os dias, rede, título, porquê/como)
PLANO_INICIAL = [
    (-1, "instagram", "Publicar a story com link (kit das 19:00)", "O bot manda-te a imagem e o link. 10 segundos: Story › Sticker Link."),
    (-1, "todas", "Responder a comentários e mensagens", "Responder depressa aumenta o alcance no Instagram e no Facebook e cria confiança."),
    (0, "facebook", "Partilhar o Top 10 de domingo em 3 grupos de promoções PT", "1 partilha por grupo por semana, sempre a respeitar as regras do grupo."),
    (0, "todas", "Rever /estado e o resumo: ajustar desconto mínimo e canais", "Se saiu pouco, baixa o desconto mínimo ou junta canais; se saiu lixo, sobe."),
    (1, "telegram", "Convidar 10 pessoas para o canal", "Família, amigos, colegas, grupos de WhatsApp onde já estás (sem spam)."),
    (2, "instagram", "Gravar 1 Reel: '3 pechinchas de hoje' (gravação de ecrã, 15 s)", "Os Reels são o que traz seguidores novos no Instagram."),
    (2, "outras", "Partilhar o canal num fórum/comunidade (ex.: Zwame, r/portugal)", "Ler as regras primeiro; mostrar uma promoção útil, não só o link."),
    (3, "todas", "Ver que promoções tiveram mais visualizações e cliques", "Aba Redes sociais › Top posts. Pedir mais promoções desse tipo."),
    (4, "telegram", "Post especial 'Fim de semana: as 5 melhores'", "Usar o botão Top 10 ou escrever à mão as 5 melhores."),
    (4, "facebook", "Partilhar 1 promoção forte em 2 grupos de Facebook", "Escolher uma com desconto ≥ 50 % ou mínimo histórico."),
    (5, "todas", "Ver o relatório da Amazon Afiliados (cliques e vendas)", "Atualizar o número de vendas no Início (prazo das 3 vendas)."),
    (6, "todas", "Planear a semana e rever metas", "Ver se as metas da semana foram cumpridas e ajustar."),
]

METAS_INICIAIS = [
    ("membros_tg", "Membros no Telegram", 100),
    ("seguidores_ig", "Seguidores no Instagram", 100),
    ("seguidores_fb", "Seguidores no Facebook", 50),
    ("vendas", "Vendas na Amazon (total)", 3),
]


# Metas do canal com prazos realistas (desde 16/12/2026, 2 membros, sem anúncios)
MARCOS = [
    (100, "2027-01-31", "5–20 €/mês", "Contactos pessoais e grupos de promoções", [
        "Publicar e fixar a mensagem de boas-vindas (botão no Início)",
        "Convidar 10 pessoas por semana: partilhar o link do canal, não links da Amazon",
        "Entrar em 10 grupos de Facebook de promoções PT e partilhar o Top 10 1x/semana em cada",
        "Story com link todos os dias às 19h (kit no Telegram)",
        "Pedir aos primeiros membros que partilhem com 1 pessoa"]),
    (500, "2027-04-30", "60–250 €/mês", "Grupos de Facebook, Reels e partilhas", [
        "2–3 Reels por semana: '3 pechinchas de hoje' em 15 s",
        "Publicar em fóruns/comunidades PT (respeitar as regras) com uma promoção útil",
        "Juntar mais canais de origem e ajustar o desconto mínimo",
        "Pedir as chaves do AliExpress; ligar a API da Amazon às 10 vendas"]),
    (1000, "2027-07-31", "150–600 €/mês", "Prime Day e Reels diários", [
        "Preparar o Prime Day de julho: post fixado e as melhores da hora",
        "Parcerias com páginas pequenas de poupança, casa, tecnologia, maternidade",
        "Reels diários; testar categorias e ver quais trazem mais membros"]),
    (5000, "2027-12-31", "800–2500 €/mês", "Black Friday, Natal, parcerias e anúncios", [
        "Grupo de discussão ligado ao canal para pedidos",
        "Anúncios para o canal (Telegram Ads/Meta), nunca links diretos da Amazon",
        "Guias de presentes por preço na Black Friday e no Natal",
        "Mais lojas: AliExpress, Worten, Fnac, PcComponentes (Awin)"]),
    (10000, "2028-06-30", "2000 €+/mês", "Escala com anúncios e mais lojas", [
        "Site com tráfego do Google (guias e Top da semana)",
        "Canais por tema (tecnologia, casa, crianças)"]),
    (20000, "2028-12-31", "4000 €+/mês", "Marca reconhecida", [
        "Cupões exclusivos negociados com marcas",
        "Ajuda externa ou mais automação na curadoria"]),
]

MISSAO_VENDAS = [
    "Até 20 dez: 30 membros (contactos) e boas-vindas fixada",
    "Até 24 dez: posts de presentes de última hora até 15 € e até 30 €",
    "Todos os dias: Top 10 às 21:30 e story com link às 19h",
    "Dar prioridade a produtos de impulso até 20 € e mínimos históricos",
    "7–31 jan: saldos — subir o volume e partilhar o Top 10 nos grupos",
    "Todas as semanas: ver cliques e vendas na Amazon e atualizar o contador",
]


def _conn():
    c = sqlite3.connect(db._DB)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS mk_tarefas (id INTEGER PRIMARY KEY AUTOINCREMENT, dia INTEGER, rede TEXT,
        titulo TEXT, nota TEXT, ativa INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS mk_feitas (tarefa INTEGER, semana TEXT, dia INTEGER, PRIMARY KEY (tarefa, semana, dia));
    CREATE TABLE IF NOT EXISTS mk_metas (chave TEXT PRIMARY KEY, nome TEXT, alvo REAL);
    CREATE TABLE IF NOT EXISTS mk_ideias (id INTEGER PRIMARY KEY AUTOINCREMENT, texto TEXT, criada_em TEXT);
    """)
    if not c.execute("SELECT 1 FROM mk_tarefas LIMIT 1").fetchone() and not db.ler_estado("mk_semeado"):
        c.executemany("INSERT INTO mk_tarefas (dia, rede, titulo, nota) VALUES (?,?,?,?)", PLANO_INICIAL)
        c.executemany("INSERT OR IGNORE INTO mk_metas (chave, nome, alvo) VALUES (?,?,?)", METAS_INICIAIS)
        c.commit()
        db.gravar_estado("mk_semeado", "1")
    return c


def semana_atual() -> str:
    a = agora().isocalendar()
    return f"{a[0]}-W{a[1]:02d}"


def estado() -> dict:
    from .config import config
    sem = semana_atual()
    with _conn() as c:
        tarefas = c.execute("SELECT id, dia, rede, titulo, nota FROM mk_tarefas WHERE ativa=1 ORDER BY dia, id").fetchall()
        feitas = {(t, d) for t, d in c.execute("SELECT tarefa, dia FROM mk_feitas WHERE semana=?", (sem,))}
        metas = c.execute("SELECT chave, nome, alvo FROM mk_metas").fetchall()
        ideias = c.execute("SELECT id, texto FROM mk_ideias ORDER BY id DESC").fetchall()
    ultimos = db.metricas(1)
    atual = {"membros_tg": None, "seguidores_fb": None, "seguidores_ig": None, "vendas": config.vendas_amazon}
    if ultimos:
        _, atual["membros_tg"], atual["seguidores_fb"], atual["seguidores_ig"] = ultimos[0]
    hist = db.metricas(8)
    inicio_semana = hist[-1] if hist else None
    calendario = []
    for d in range(7):
        itens = []
        for tid, dia, rede, titulo, nota in tarefas:
            if dia == d or dia == -1:
                itens.append({"id": tid, "rede": rede, "titulo": titulo, "nota": nota, "diaria": dia == -1,
                              "feita": (tid, d) in feitas})
        calendario.append({"dia": DIAS[d], "n": d, "tarefas": itens})
    total = sum(len(x["tarefas"]) for x in calendario)
    feitas_n = sum(1 for x in calendario for t in x["tarefas"] if t["feita"])
    # projeção: ritmo de crescimento dos últimos dias -> chega a cada meta a tempo?
    from datetime import date, timedelta
    membros = atual["membros_tg"] or 0
    ritmo = None
    if len(hist) >= 2 and hist[0][1] is not None and hist[-1][1] is not None:
        dias = max(1, (date.fromisoformat(hist[0][0]) - date.fromisoformat(hist[-1][0])).days)
        ritmo = (hist[0][1] - hist[-1][1]) / dias
    marcos = []
    ativo = None
    for alvo, prazo, ganho, foco, acoes in MARCOS:
        feito = membros >= alvo
        if not feito and ativo is None:
            ativo = alvo
        dias_falta = (date.fromisoformat(prazo) - agora().date()).days
        previsto = None
        if not feito and ritmo and ritmo > 0:
            previsto = (agora().date() + timedelta(days=round((alvo - membros) / ritmo))).isoformat()
        por_dia = round((alvo - membros) / dias_falta, 1) if not feito and dias_falta > 0 else None
        marcos.append({"alvo": alvo, "prazo": prazo, "ganho": ganho, "foco": foco, "acoes": acoes,
                       "feito": feito, "ativo": alvo == ativo, "dias_falta": dias_falta, "previsto": previsto,
                       "por_dia": por_dia, "em_dia": (previsto <= prazo) if previsto else None})
    feitas_m = set(json.loads(db.ler_estado("missao_feitas") or "[]"))
    vendas30 = int(db.ler_estado("vendas_30d") or 0)
    fim = date(2027, 1, 31)
    missao = {"vendas": vendas30, "alvo": 10, "prazo": fim.isoformat(), "dias": (fim - agora().date()).days,
              "cliques_dia": 5, "itens": [{"i": i, "texto": t, "feito": i in feitas_m} for i, t in enumerate(MISSAO_VENDAS)]}
    return {
        "marcos": marcos, "ritmo_membros_dia": round(ritmo, 1) if ritmo is not None else None, "missao": missao,
        "semana": sem, "hoje": agora().weekday(), "calendario": calendario,
        "progresso": {"feitas": feitas_n, "total": total},
        "metas": [{"chave": k, "nome": n, "alvo": a, "atual": atual.get(k),
                   "semana_passada": (inicio_semana[{"membros_tg": 1, "seguidores_fb": 2, "seguidores_ig": 3}[k]]
                                      if inicio_semana and k in ("membros_tg", "seguidores_fb", "seguidores_ig") else None)}
                  for k, n, a in metas],
        "ideias": [{"id": i, "texto": t} for i, t in ideias],
        "tarefas": [{"id": t, "dia": d, "rede": r, "titulo": ti, "nota": n} for t, d, r, ti, n in tarefas],
    }


def marcar(tarefa: int, dia: int, feita: bool) -> None:
    with _conn() as c:
        if feita:
            c.execute("INSERT OR IGNORE INTO mk_feitas (tarefa, semana, dia) VALUES (?,?,?)", (tarefa, semana_atual(), dia))
        else:
            c.execute("DELETE FROM mk_feitas WHERE tarefa=? AND semana=? AND dia=?", (tarefa, semana_atual(), dia))


def nova_tarefa(dia: int, rede: str, titulo: str, nota: str = "") -> int:
    with _conn() as c:
        return c.execute("INSERT INTO mk_tarefas (dia, rede, titulo, nota) VALUES (?,?,?,?)",
                         (int(dia), rede[:20], titulo[:200], nota[:300])).lastrowid


def apagar_tarefa(tid: int) -> None:
    with _conn() as c:
        c.execute("UPDATE mk_tarefas SET ativa=0 WHERE id=?", (tid,))


def definir_meta(chave: str, alvo: float) -> None:
    with _conn() as c:
        c.execute("UPDATE mk_metas SET alvo=? WHERE chave=?", (float(alvo), chave))


def nova_ideia(texto: str) -> int:
    with _conn() as c:
        return c.execute("INSERT INTO mk_ideias (texto, criada_em) VALUES (?,?)",
                         (texto[:500], agora().isoformat(timespec="seconds"))).lastrowid


def apagar_ideia(iid: int) -> None:
    with _conn() as c:
        c.execute("DELETE FROM mk_ideias WHERE id=?", (iid,))


def tarefas_de_hoje() -> list[str]:
    hoje = estado()["calendario"][agora().weekday()]
    return [t["titulo"] for t in hoje["tarefas"] if not t["feita"]]


def missao_marcar(i: int, feito: bool) -> None:
    feitas = set(json.loads(db.ler_estado("missao_feitas") or "[]"))
    (feitas.add if feito else feitas.discard)(int(i))
    db.gravar_estado("missao_feitas", json.dumps(sorted(feitas)))


def missao_vendas(n: int) -> None:
    db.gravar_estado("vendas_30d", str(max(0, int(n))))
