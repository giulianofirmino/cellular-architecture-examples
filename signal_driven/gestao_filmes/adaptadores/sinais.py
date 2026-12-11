"""Gestão de Filmes em Signal-Driven: executa ConsultarSessao e devolve o resultado Sessao."""
from __future__ import annotations

from nosso_cinema.gestao_filmes.aplicacao import ConsultarSessao
from signals import Cell, Signal, SignalClient

# [livro:sd_gestao_celula]
CELULA = (Cell.named("gestao-filmes").in_group("Programação")
              .emits("FilmeCadastrado", "SessaoProgramada", "SessaoCancelada", "Sessao")
              .interested_in("ConsultarSessao"))                      # quem executa declara só o nome
# [/livro:sd_gestao_celula]


async def conectar() -> SignalClient:
    return await SignalClient.connect(CELULA)


def receber(signals: SignalClient, consultar: ConsultarSessao) -> None:
    # [livro:sd_gestao_consultar]
    async def consultar_sessao(c: Signal) -> None:
        encontrada = await consultar.executar(c.get("sessaoId"))
        sessao, filme = encontrada or (None, None)
        await signals.emit(Signal.result("Sessao", correlationid=c.correlationid, data={
            "sessaoId": c.get("sessaoId"), "encontrada": sessao is not None,
            **({"filme": filme.titulo, "classificacao": filme.classificacao, "sala": sessao.sala,
                "inicio": sessao.inicio.isoformat()} if sessao else {})}))

    signals.on("ConsultarSessao", consultar_sessao)
    # [/livro:sd_gestao_consultar]
    signals.start()
