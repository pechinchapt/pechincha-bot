"""Base de dados local (SQLite): publicadas, fila, notas, métricas e erros."""
import json
import sqlite3
from dataclasses import asdict
from datetime import datetime, timedelta

from .config import DATA_DIR, agora
from .models import Oferta

_DB = DATA_DIR / "pechincha.db"
_IMGS = DATA_DIR / "imagens"
_IMGS.mkdir(exist_ok=True)


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(_DB)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS publicadas (
        id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT, plataforma TEXT, titulo TEXT,
        preco REAL, desconto INTEGER, url TEXT, origem TEXT, redes TEXT,
        tg_msg_id INTEGER, publicada_em TEXT);
    CREATE INDEX IF NOT EXISTS ix_pub_uid ON publicadas(uid);
    CREATE TABLE IF NOT EXISTS fila (
        id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT UNIQUE, dados TEXT, criada_em TEXT);
    CREATE TABLE IF NOT EXISTS notas (
        id INTEGER PRIMARY KEY AUTOINCREMENT, texto TEXT, feita INTEGER DEFAULT 0, criada_em TEXT);
    CREATE TABLE IF NOT EXISTS metricas (
        dia TEXT PRIMARY KEY, membros_tg INTEGER, seguidores_fb INTEGER, seguidores_ig INTEGER);
    CREATE TABLE IF NOT EXISTS erros (
        id INTEGER PRIMARY KEY AUTOINCREMENT, quando TEXT, rede TEXT, mensagem TEXT);
    CREATE TABLE IF NOT EXISTS estado (chave TEXT PRIMARY KEY, valor TEXT);
    """)
    return c


def _iso(d: datetime | None = None) -> str:
    return (d or agora()).isoformat(timespec="seconds")


# ── publicadas ──────────────────────────────────────────────────────

def ja_publicada(uid: str, dentro_de_dias: int) -> bool:
    with _conn() as c:
        row = c.execute("SELECT publicada_em FROM publicadas WHERE uid=? ORDER BY id DESC LIMIT 1",
                        (uid,)).fetchone()
    if not row:
        return False
    return agora() - datetime.fromisoformat(row[0]) < timedelta(days=dentro_de_dias)


def registar(o: Oferta, redes: dict, tg_msg_id: int | None = None) -> None:
    with _conn() as c:
        c.execute("INSERT INTO publicadas (uid, plataforma, titulo, preco, desconto, url, origem,"
                  " redes, tg_msg_id, publicada_em) VALUES (?,?,?,?,?,?,?,?,?,?)",
                  (o.uid, o.plataforma, o.titulo, o.preco, o.desconto, o.url_afiliado, o.origem,
                   json.dumps(redes, ensure_ascii=False), tg_msg_id, _iso()))


def publicadas_desde(desde: datetime) -> list[dict]:
    with _conn() as c:
        c.row_factory = sqlite3.Row
        rows = c.execute("SELECT * FROM publicadas WHERE publicada_em >= ? ORDER BY id",
                         (_iso(desde),)).fetchall()
    return [dict(r) for r in rows]


def total_publicadas() -> int:
    with _conn() as c:
        return c.execute("SELECT COUNT(*) FROM publicadas").fetchone()[0]


# ── fila ────────────────────────────────────────────────────────────

def _para_json(o: Oferta) -> str:
    d = asdict(o)
    if o.imagem_bytes:
        caminho = _IMGS / f"{o.uid.replace(':', '_')}.jpg"
        caminho.write_bytes(o.imagem_bytes)
        d["imagem_bytes"] = str(caminho)
    d["visto_em"] = o.visto_em.isoformat() if o.visto_em else None
    return json.dumps(d, ensure_ascii=False)


def _de_json(s: str) -> Oferta:
    d = json.loads(s)
    if d.get("imagem_bytes"):
        try:
            with open(d["imagem_bytes"], "rb") as f:
                d["imagem_bytes"] = f.read()
        except OSError:
            d["imagem_bytes"] = None
    if d.get("visto_em"):
        d["visto_em"] = datetime.fromisoformat(d["visto_em"])
    return Oferta(**d)


def por_na_fila(o: Oferta) -> bool:
    """False se já estava na fila."""
    with _conn() as c:
        cur = c.execute("INSERT OR IGNORE INTO fila (uid, dados, criada_em) VALUES (?,?,?)",
                        (o.uid, _para_json(o), _iso()))
        return cur.rowcount > 0


def proxima_da_fila() -> tuple[int, Oferta] | None:
    with _conn() as c:
        row = c.execute("SELECT id, dados FROM fila ORDER BY id LIMIT 1").fetchone()
    return (row[0], _de_json(row[1])) if row else None


def atualizar_fila(fid: int, o: Oferta) -> None:
    with _conn() as c:
        c.execute("UPDATE fila SET dados=? WHERE id=?", (_para_json(o), fid))


def prontas(espera_sem_preco_s: int = 90) -> list[tuple[int, Oferta]]:
    """Itens da fila prontos a sair (por ordem de chegada)."""
    with _conn() as c:
        rows = c.execute("SELECT id, dados, criada_em FROM fila ORDER BY id").fetchall()
    out = []
    for fid, dados, criada in rows:
        o = _de_json(dados)
        if o.preco or agora() - datetime.fromisoformat(criada) > timedelta(seconds=espera_sem_preco_s):
            out.append((fid, o))
    return out


def proxima_pronta(espera_sem_preco_s: int = 90) -> tuple[int, Oferta] | None:
    """O 1.º da fila, mas dá tempo a quem não tem preço (para responderes com ele)."""
    with _conn() as c:
        rows = c.execute("SELECT id, dados, criada_em FROM fila ORDER BY id").fetchall()
    for fid, dados, criada in rows:
        o = _de_json(dados)
        if o.preco or agora() - datetime.fromisoformat(criada) > timedelta(seconds=espera_sem_preco_s):
            return fid, o
    return None


def tirar_da_fila(fid: int) -> None:
    with _conn() as c:
        c.execute("DELETE FROM fila WHERE id=?", (fid,))


def listar_fila() -> list[tuple[int, Oferta]]:
    with _conn() as c:
        rows = c.execute("SELECT id, dados FROM fila ORDER BY id").fetchall()
    return [(r[0], _de_json(r[1])) for r in rows]


def limpar_fila() -> int:
    with _conn() as c:
        return c.execute("DELETE FROM fila").rowcount


# ── notas / a fazer ─────────────────────────────────────────────────

def nova_nota(texto: str) -> int:
    with _conn() as c:
        return c.execute("INSERT INTO notas (texto, criada_em) VALUES (?,?)", (texto, _iso())).lastrowid


def notas(incluir_feitas: bool = False) -> list[tuple[int, str, int]]:
    q = "SELECT id, texto, feita FROM notas" + ("" if incluir_feitas else " WHERE feita=0") + " ORDER BY id"
    with _conn() as c:
        return c.execute(q).fetchall()


def marcar_feita(nid: int) -> bool:
    with _conn() as c:
        return c.execute("UPDATE notas SET feita=1 WHERE id=?", (nid,)).rowcount > 0


# ── métricas / erros / estado ───────────────────────────────────────

def guardar_metricas(membros_tg=None, seguidores_fb=None, seguidores_ig=None) -> None:
    dia = agora().date().isoformat()
    with _conn() as c:
        c.execute("INSERT INTO metricas (dia) VALUES (?) ON CONFLICT(dia) DO NOTHING", (dia,))
        for col, v in (("membros_tg", membros_tg), ("seguidores_fb", seguidores_fb),
                       ("seguidores_ig", seguidores_ig)):
            if v is not None:
                c.execute(f"UPDATE metricas SET {col}=? WHERE dia=?", (v, dia))


def metricas(dias: int = 8) -> list[tuple]:
    with _conn() as c:
        return c.execute("SELECT dia, membros_tg, seguidores_fb, seguidores_ig FROM metricas"
                         " ORDER BY dia DESC LIMIT ?", (dias,)).fetchall()


def registar_erro(rede: str, mensagem: str) -> None:
    with _conn() as c:
        c.execute("INSERT INTO erros (quando, rede, mensagem) VALUES (?,?,?)", (_iso(), rede, mensagem[:500]))


def erros_recentes(n: int = 5) -> list[tuple]:
    with _conn() as c:
        return c.execute("SELECT quando, rede, mensagem FROM erros ORDER BY id DESC LIMIT ?", (n,)).fetchall()


def ler_estado(chave: str, padrao: str | None = None) -> str | None:
    with _conn() as c:
        row = c.execute("SELECT valor FROM estado WHERE chave=?", (chave,)).fetchone()
    return row[0] if row else padrao


def gravar_estado(chave: str, valor: str) -> None:
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO estado (chave, valor) VALUES (?,?)", (chave, valor))


def publicadas_hoje_em(rede: str) -> int:
    inicio = agora().replace(hour=0, minute=0, second=0, microsecond=0)
    return sum(1 for p in publicadas_desde(inicio) if json.loads(p["redes"] or "{}").get(rede) == "ok")


def contar_hoje(chave: str) -> int:
    v = ler_estado(chave, "")
    dia = agora().date().isoformat()
    if not v or not v.startswith(dia):
        return 0
    return int(v.split("|")[1])


def somar_hoje(chave: str) -> int:
    n = contar_hoje(chave) + 1
    gravar_estado(chave, f"{agora().date().isoformat()}|{n}")
    return n
