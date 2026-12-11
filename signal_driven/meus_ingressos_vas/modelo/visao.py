"""O modelo de leitura do Meus Ingressos: quais sinais compõem a visão e como ela é lida."""
from __future__ import annotations

from signals import Signal

# [livro:sd_partes]
# sinal -> (chave de correlação, parte da visão, campos que ele preenche)
PARTES = {
    "CompraCriada":       ("compraId", "compra",       lambda d: {"cliente": d["clienteId"], "cpf": d.get("cpf"),
                                                                   "sessao": d["sessaoId"]}),
    "AssentosReservados": ("compraId", "assentos",     lambda d: {"assentos": d["assentos"], "valor": d["valor"]}),
    "PagamentoAprovado":  ("compraId", "pagamento",    lambda d: {"situacao": "APROVADO", "pagamentoId": d["pagamentoId"]}),
    "PagamentoRecusado":  ("compraId", "pagamento",    lambda d: {"situacao": "RECUSADO", "motivo": d.get("motivo")}),
    "IngressosEmitidos":  ("compraId", "ingressos",    lambda d: {"codigos": d["ingressos"]}),
    "CompraCancelada":    ("compraId", "cancelamento", lambda d: {"motivo": d.get("motivo")}),
}
# [/livro:sd_partes]

# [livro:sd_enriquecer]
# o comando de consulta que enriquece a visão, descrito por quem o emite, e o que ele produz
CONSULTAR_SESSAO = Signal(
    "ConsultarSessao",
    "Consulta o filme, a sala e o horário de uma sessão.",
    schemas={"V1": {"type": "object", "required": ["sessaoId"],
                    "properties": {"sessaoId": {"type": "string"}}}},
    produz=("Sessao",),
    contextgroup="Programação",
)


def sessao(d: dict) -> dict:
    """A parte que o resultado Sessao preenche em todas as compras dessa sessão."""
    return {"filme": d.get("filme"), "sala": d.get("sala"), "inicio": d.get("inicio")}
# [/livro:sd_enriquecer]

# [livro:sd_complexo]
# o evento complexo: um fato novo, com nome e schema próprios, que combina os sinais de quatro células
COMPRA_CONSOLIDADA = Signal(
    "CompraConsolidada",
    "A compra está completa: sessão, assentos, pagamento aprovado e ingressos emitidos.",
    schemas={"V1": {"type": "object", "required": ["compraId", "filme", "sala", "inicio", "assentos", "ingressos"],
                    "properties": {"compraId": {"type": "string"}, "filme": {"type": "string"},
                                   "sala": {"type": "string"}, "inicio": {"type": "string"},
                                   "assentos": {"type": "array"}, "ingressos": {"type": "array"},
                                   "suspeita": {"type": "boolean"}}}},
)
# [/livro:sd_complexo]

# [livro:sd_completa]
# o evento complexo sai quando estas informações estão no documento, e ainda não foi emitido
PRESENTES = {"sessao": {"$exists": True}, "assentos": {"$exists": True}, "pagamento.situacao": "APROVADO",
             "ingressos": {"$exists": True}, "emitidaEm": {"$exists": False}}
# [/livro:sd_completa]


def completa(compra: dict) -> bool:
    """O mesmo critério de PRESENTES, para quem não usa o MongoDB (como os testes)."""
    return ("sessao" in compra and "assentos" in compra and "ingressos" in compra
            and compra.get("pagamento", {}).get("situacao") == "APROVADO" and "emitidaEm" not in compra)


def situacao(compra: dict) -> str:
    if "cancelamento" in compra:
        return "CANCELADA"
    if "ingressos" in compra:
        return "CONCLUIDA"
    pagamento = compra.get("pagamento", {}).get("situacao")
    if pagamento:
        return "PAGA" if pagamento == "APROVADO" else "PAGAMENTO_RECUSADO"
    return "RESERVADA" if "assentos" in compra else "CRIADA"


# [livro:sd_resumo]
def resumo(compra: dict) -> dict:
    """A visão pronta para a tela: tudo já está no documento, sem junção na leitura."""
    sessao = compra.get("sessao", {})
    return {"compraId": compra["_id"], "situacao": situacao(compra), "suspeita": compra.get("suspeita", False),
            "filme": sessao.get("filme"), "sala": sessao.get("sala"), "inicio": sessao.get("inicio"),
            "assentos": compra.get("assentos", {}).get("assentos", []),
            "ingressos": compra.get("ingressos", {}).get("codigos", [])}
# [/livro:sd_resumo]
