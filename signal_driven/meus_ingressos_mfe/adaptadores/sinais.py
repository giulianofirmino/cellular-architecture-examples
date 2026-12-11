"""Sinais do micro frontend Meus Ingressos, em que o cliente consulta e cancela as suas compras.

Quem emite um comando é o dono do seu contrato: descreve-o com a descrição, o schema, o grupo
de contextos a que pertence e o que ele produz. Descrito assim, o comando é uma ação do registry.
"""
from __future__ import annotations

from signals import Cell, Signal, SignalClient

# [livro:sd_acao]
# quem emite o comando descreve o contrato: descrição, schema, grupo e o que ele produz
CANCELAR_COMPRA = Signal(
    "CancelarCompra",
    "Cancela uma compra ainda não utilizada e estorna o pagamento.",
    schemas={"V1": {"type": "object", "required": ["compraId", "motivo"],
                    "properties": {"compraId": {"type": "string"}, "motivo": {"type": "string"}}}},
    produz=("CompraCancelada", "CancelamentoRecusado"),
    contextgroup="Vendas")
# [omitir]
CONSULTAR_SITUACAO_COMPRA = Signal(
    "ConsultarSituacaoCompra",
    "Consulta a situação de uma compra: pagamento, ingressos e cancelamento.",
    schemas={"V1": {"type": "object", "required": ["compraId"], "properties": {"compraId": {"type": "string"}}}},
    produz=("SituacaoCompra",),
    contextgroup="Vendas")
# [/omitir]


async def conectar() -> SignalClient:
    return await SignalClient.connect(
        Cell.named("meus-ingressos")
            .emits(CANCELAR_COMPRA, CONSULTAR_SITUACAO_COMPRA)
            .interested_in("CompraCancelada", "CancelamentoRecusado", "SituacaoCompra"))
# [/livro:sd_acao]
