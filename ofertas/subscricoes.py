"""Subscrições e custos do negócio: o que se paga, quanto, desde quando e onde cancelar.

Fica guardado em data/subscricoes.json (vai junto na cópia de segurança e na exportação para o servidor).
O botão "Cancelar" abre a página certa de cada serviço — o cancelamento é sempre feito por ti lá,
para não haver nada apagado por engano (ex.: apagar o servidor sem exportar os dados).
"""
from __future__ import annotations

import json
import uuid
from datetime import date

from .config import DATA_DIR, agora

_F = DATA_DIR / "subscricoes.json"
CICLOS = {"mes": "por mês", "ano": "por ano", "unico": "pagamento único", "gratis": "grátis"}

INICIAIS = [
    {"nome": "Servidor Hetzner (CPX02)", "para": "Bot a correr 24 h sem o PC ligado", "preco": 6.75, "ciclo": "mes",
     "inicio": "2026-12-16", "estado": "ativa",
     "gerir": "https://console.hetzner.com/projects", "cancelar": "https://console.hetzner.com/projects",
     "como": "Servers → pechincha → Delete. Exporta os dados na app antes. Cobra à hora até ao teto mensal: deixa de cobrar quando o servidor é apagado (desligar não chega)."},
    {"nome": "Anúncios Facebook (campanha de lançamento)", "para": "Trazer membros para o canal", "preco": 50.0, "ciclo": "unico",
     "inicio": "2026-12-18", "fim": "2026-12-30", "estado": "planeada",
     "gerir": "https://adsmanager.facebook.com/", "cancelar": "https://adsmanager.facebook.com/",
     "como": "No Gestor de Anúncios desliga o interruptor da campanha (pausa). Só pagas o que já foi gasto."},
    {"nome": "Domínio (ex.: pechincha.pt)", "para": "Endereço próprio para o site", "preco": 12.0, "ciclo": "ano",
     "inicio": "2027-01-15", "estado": "planeada", "gerir": "", "cancelar": "",
     "como": "Desliga a renovação automática no registador."},
    {"nome": "GitHub (site + código)", "para": "Site pechinchapt.github.io e cópia do programa", "preco": 0, "ciclo": "gratis",
     "inicio": "2026-12-16", "estado": "ativa", "gerir": "https://github.com/settings/tokens", "cancelar": "https://github.com/settings/tokens",
     "como": "Grátis. Para cortar o acesso do bot, apaga o token."},
    {"nome": "healthchecks.io", "para": "Alerta se o bot parar", "preco": 0, "ciclo": "gratis",
     "inicio": "2026-12-16", "estado": "ativa", "gerir": "https://healthchecks.io/", "cancelar": "https://healthchecks.io/accounts/profile/",
     "como": "Grátis (plano Hobbyist)."},
    {"nome": "Amazon Afiliados (pechinchapt-21)", "para": "Comissões das vendas", "preco": 0, "ciclo": "gratis",
     "inicio": "2026-12-15", "estado": "ativa", "gerir": "https://afiliados.amazon.es/home", "cancelar": "",
     "como": "Grátis. A conta fecha sozinha se não houver 3 vendas em 180 dias."},
    {"nome": "Telegram, Facebook e Instagram", "para": "Canal e páginas", "preco": 0, "ciclo": "gratis",
     "inicio": "2026-12-15", "estado": "ativa", "gerir": "", "cancelar": "", "como": "Grátis."},
]


def _ler() -> list[dict]:
    if not _F.exists():
        itens = [dict(i, id=uuid.uuid4().hex[:8]) for i in INICIAIS]
        _gravar(itens)
        return itens
    try:
        return json.loads(_F.read_text(encoding="utf-8"))
    except Exception:
        return []


def _gravar(itens: list[dict]) -> None:
    _F.parent.mkdir(parents=True, exist_ok=True)
    _F.write_text(json.dumps(itens, ensure_ascii=False, indent=1), encoding="utf-8")


def _mensal(s: dict) -> float:
    if s.get("estado") != "ativa":
        return 0.0
    p = float(s.get("preco") or 0)
    return {"mes": p, "ano": p / 12}.get(s.get("ciclo"), 0.0)


def _proximo(s: dict) -> str:
    """Próxima cobrança aproximada."""
    if s.get("estado") not in ("ativa", "planeada"):
        return ""
    hoje = agora().date()
    try:
        ini = date.fromisoformat(s.get("inicio") or "")
    except ValueError:
        return ""
    c = s.get("ciclo")
    if ini > hoje:
        return ini.isoformat()
    if c == "mes":   # Hetzner e afins faturam no início do mês seguinte
        return date(hoje.year + (hoje.month == 12), hoje.month % 12 + 1, 1).isoformat()
    if c == "ano":
        try:
            p = ini.replace(year=hoje.year)
        except ValueError:
            p = ini.replace(year=hoje.year, day=28)
        return (p if p >= hoje else p.replace(year=hoje.year + 1)).isoformat()
    return ""


def estado() -> dict:
    itens = _ler()
    for s in itens:
        s["mensal"] = round(_mensal(s), 2)
        s["proximo"] = _proximo(s)
        s["ciclo_txt"] = CICLOS.get(s.get("ciclo"), s.get("ciclo", ""))
    ordem = {"ativa": 0, "planeada": 1, "cancelada": 2}
    itens.sort(key=lambda s: (ordem.get(s.get("estado"), 3), -float(s.get("preco") or 0)))
    mes = round(sum(s["mensal"] for s in itens), 2)
    unicos = round(sum(float(s.get("preco") or 0) for s in itens
                       if s.get("ciclo") == "unico" and s.get("estado") in ("ativa", "planeada")), 2)
    return {"itens": itens, "por_mes": mes, "por_ano": round(mes * 12, 2), "unicos": unicos,
            "ativas": sum(1 for s in itens if s.get("estado") == "ativa" and float(s.get("preco") or 0) > 0)}


def guardar(d: dict) -> dict:
    itens = _ler()
    campos = ("nome", "para", "preco", "ciclo", "inicio", "fim", "estado", "gerir", "cancelar", "como")
    novo = {k: d.get(k) for k in campos if k in d}
    if "preco" in novo:
        novo["preco"] = round(float(str(novo["preco"] or 0).replace(",", ".")), 2)
    if not (novo.get("nome") or d.get("id")):
        raise RuntimeError("dá um nome à subscrição")
    for k in ("gerir", "cancelar"):
        if novo.get(k) and not str(novo[k]).startswith("https://"):
            raise RuntimeError("os links têm de começar por https://")
    if d.get("id"):
        for s in itens:
            if s["id"] == d["id"]:
                s.update(novo)
                break
        else:
            raise RuntimeError("subscrição não encontrada")
    else:
        novo.setdefault("estado", "ativa")
        novo.setdefault("ciclo", "mes")
        novo.setdefault("inicio", agora().date().isoformat())
        novo["id"] = uuid.uuid4().hex[:8]
        itens.append(novo)
    _gravar(itens)
    return {"ok": True}


def mudar_estado(ident: str, estado_novo: str) -> dict:
    if estado_novo not in ("ativa", "planeada", "cancelada"):
        raise RuntimeError("estado inválido")
    itens = _ler()
    for s in itens:
        if s["id"] == ident:
            s["estado"] = estado_novo
            if estado_novo == "cancelada":
                s["fim"] = agora().date().isoformat()
            _gravar(itens)
            return {"ok": True}
    raise RuntimeError("subscrição não encontrada")


def apagar(ident: str) -> dict:
    itens = [s for s in _ler() if s["id"] != ident]
    _gravar(itens)
    return {"ok": True}
