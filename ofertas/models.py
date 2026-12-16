from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Oferta:
    plataforma: str                    # "amazon" | "aliexpress"
    id_produto: str                    # ASIN ou id do AliExpress
    titulo: str
    url_afiliado: str                  # link com a tua tag (Telegram)
    url_produto: str = ""
    preco: float | None = None
    preco_original: float | None = None
    desconto_pct: int | None = None
    imagem: str | None = None          # URL da imagem
    imagem_bytes: bytes | None = None  # foto vinda de um post reencaminhado
    extras: list[str] = field(default_factory=list)   # "Mínimo histórico", "Cupão X"…
    cupao: str | None = None
    minimo_historico: bool = False
    visto_em: datetime | None = None   # quando o preço/desconto foi visto
    origem: str = "auto"               # auto | link | reencaminhada

    @property
    def uid(self) -> str:
        return f"{self.plataforma}:{self.id_produto}"

    @property
    def desconto(self) -> int | None:
        if self.desconto_pct:
            return self.desconto_pct
        if self.preco and self.preco_original and self.preco_original > self.preco:
            return round(100 * (1 - self.preco / self.preco_original))
        return None

    def link_para(self, rede: str) -> str:
        """Mesmo produto, tag da rede (Amazon) — para saber de onde vêm as vendas."""
        from .config import config
        if self.plataforma != "amazon":
            return self.url_afiliado
        tag = {"facebook": config.amazon_tag_fb, "instagram": config.amazon_tag_ig}.get(rede, config.amazon_tag)
        return f"https://www.amazon.es/dp/{self.id_produto}?tag={tag}"
