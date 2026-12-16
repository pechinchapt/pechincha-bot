import re


def preco_pt(valor: float) -> str:
    """12.5 -> '12,50 €' · 1234.5 -> '1234,50 €' (formato português)."""
    return f"{valor:.2f}".replace(".", ",") + " €"


def parse_preco(texto: str | None) -> float | None:
    """'19,99€' / '1.299,00 €' / '19.99' -> float."""
    t = re.sub(r"[^\d,.]", "", texto or "")
    if not t:
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif t.count(".") > 1:
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


def extrair_urls(texto: str | None) -> list[str]:
    return [u.rstrip(").,;!»\"'") for u in re.findall(r"https?://\S+", texto or "")]
