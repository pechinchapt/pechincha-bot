"""Links de convite do canal, um por origem (anúncio, bio do Instagram, site…),
para saber de onde vêm os membros. O bot vê cada entrada/saída no canal e
atribui-a ao link usado (quem entra pelo link público fica em "Link público")."""
import sqlite3

from . import db
from .config import agora, config

RECOMENDADOS = ["Anúncio Facebook", "Bio Instagram", "Site", "Grupos Facebook", "Amigos e família", "Página Facebook"]


def link_de(nome: str) -> str:
    """Link de convite com este nome (vazio se não existir)."""
    try:
        for c in estado():
            if c.get("nome") == nome and c.get("link"):
                return c["link"]
    except Exception:
        pass
    return ""


def _conn():
    c = sqlite3.connect(db._DB)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS convites (link TEXT PRIMARY KEY, nome TEXT, criado_em TEXT);
    CREATE TABLE IF NOT EXISTS entradas (id INTEGER PRIMARY KEY AUTOINCREMENT, link TEXT, user_id INTEGER,
        tipo TEXT, quando TEXT);
    """)
    return c


async def criar(bot, nome: str) -> dict:
    nome = (nome or "").strip()[:32]
    if not nome:
        raise RuntimeError("dá um nome ao link (ex.: Anúncio Facebook)")
    with _conn() as c:
        if c.execute("SELECT 1 FROM convites WHERE nome=?", (nome,)).fetchone():
            raise RuntimeError("já existe um link com esse nome")
    lnk = await bot.create_chat_invite_link(config.chat_id, name=nome)
    with _conn() as c:
        c.execute("INSERT INTO convites (link, nome, criado_em) VALUES (?,?,?)",
                  (lnk.invite_link, nome, agora().isoformat(timespec="seconds")))
    return {"nome": nome, "link": lnk.invite_link}


async def criar_recomendados(bot) -> int:
    with _conn() as c:
        existentes = {n for (n,) in c.execute("SELECT nome FROM convites")}
    n = 0
    for nome in RECOMENDADOS:
        if nome not in existentes:
            await criar(bot, nome)
            n += 1
    return n


def registar(user_id: int, link: str | None, entrou: bool) -> None:
    with _conn() as c:
        if entrou:
            c.execute("INSERT INTO entradas (link, user_id, tipo, quando) VALUES (?,?,?,?)",
                      (link or "publico", user_id, "entrou", agora().isoformat(timespec="seconds")))
        else:
            row = c.execute("SELECT link, tipo FROM entradas WHERE user_id=? AND tipo IN ('entrou','teste') ORDER BY id DESC LIMIT 1",
                            (user_id,)).fetchone()
            tipo = "teste-saiu" if row and row[1] == "teste" else "saiu"
            c.execute("INSERT INTO entradas (link, user_id, tipo, quando) VALUES (?,?,?,?)",
                      (row[0] if row else "desconhecido", user_id, tipo, agora().isoformat(timespec="seconds")))


def estado() -> list[dict]:
    hoje = agora().date().isoformat()
    semana = (agora().date().toordinal() - 6)
    with _conn() as c:
        links = c.execute("SELECT link, nome FROM convites ORDER BY criado_em").fetchall()
        mov = c.execute("SELECT link, tipo, quando FROM entradas").fetchall()
    nomes = {l: n for l, n in links}
    out = {l: {"link": l, "nome": n, "entradas": 0, "saidas": 0, "hoje": 0, "semana": 0} for l, n in links}
    for link, tipo, quando in mov:
        if link not in out:
            out[link] = {"link": None, "nome": {"publico": "Link público / pesquisa"}.get(link, "Outros"),
                         "entradas": 0, "saidas": 0, "hoje": 0, "semana": 0}
        x = out[link]
        if tipo in ("teste", "teste-saiu"):
            continue
        if tipo == "entrou":
            x["entradas"] += 1
            if quando[:10] == hoje:
                x["hoje"] += 1
            from datetime import date
            if date.fromisoformat(quando[:10]).toordinal() >= semana:
                x["semana"] += 1
        else:
            x["saidas"] += 1
    for x in out.values():
        x["liquido"] = x["entradas"] - x["saidas"]
        x["retencao"] = round(100 * x["liquido"] / x["entradas"]) if x["entradas"] else None
    return sorted(out.values(), key=lambda x: x["entradas"], reverse=True)


def marcar_teste(dia: str, link: str = "publico") -> int:
    """Marca como contas de teste (membros falsos) as entradas desse dia por esse link: deixam de contar."""
    with _conn() as c:
        n = c.execute("UPDATE entradas SET tipo='teste' WHERE tipo='entrou' AND link=? AND substr(quando,1,10)=?",
                      (link, dia)).rowcount
        c.execute("UPDATE entradas SET tipo='teste-saiu' WHERE tipo='saiu' AND user_id IN "
                  "(SELECT user_id FROM entradas WHERE tipo='teste')")
    return n


def teste_ativos() -> int:
    """Contas de teste que ainda estão no canal (para descontar do número de membros)."""
    with _conn() as c:
        e = c.execute("SELECT COUNT(DISTINCT user_id) FROM entradas WHERE tipo='teste'").fetchone()[0]
        s = c.execute("SELECT COUNT(DISTINCT user_id) FROM entradas WHERE tipo='teste-saiu'").fetchone()[0]
    return max(0, e - s)


def reais(n):
    """Número de membros sem as contas de teste."""
    try:
        return None if n is None else max(0, int(n) - teste_ativos())
    except Exception:
        return n
