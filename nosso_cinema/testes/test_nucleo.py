"""Testa o núcleo do Nosso Cinema em memória: os modelos e os casos de uso de cada contexto, e o
fluxo da compra conduzido pela orquestração, com o caminho feliz e as compensações.

    python nosso_cinema/testes/test_nucleo.py      (a partir da pasta exemplos)
"""
import asyncio
import pathlib
import sys
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from nosso_cinema.carrinho_compras.aplicacao import (AprovarPagamento, EstornarPagamento,  # noqa: E402
                                                        RegistrarResultado, RespostaDoGateway)
from nosso_cinema.comum.portas import ConflitoDeVersao  # noqa: E402
from nosso_cinema.compra_ingressos.aplicacao import (CancelarCompra, CancelarComprasSessao,  # noqa: E402
                                                        ConcluirCompra, ConduzirCompra, ConfirmarCompra,
                                                        CriarCompra, ReservarAssentos, SessaoNaoEncontrada)
from nosso_cinema.compra_ingressos.modelo import AssentosIndisponiveis, Compra  # noqa: E402
from nosso_cinema.comum.modelo import Dinheiro  # noqa: E402
from nosso_cinema.emissao_ingressos.aplicacao import CancelarIngressos, EmitirIngressos  # noqa: E402
from nosso_cinema.gestao_filmes.aplicacao import CadastrarFilme, CancelarSessao, ProgramarSessao  # noqa: E402
from nosso_cinema.gestao_filmes.modelo import Sala  # noqa: E402
from nosso_cinema.memoria import (AgendaEmMemoria, ComandosEmMemoria, ComprasEmMemoria,  # noqa: E402
                                  EventosEmMemoria, FilmesEmMemoria, GatewayFalso, GestaoFilmesLocal,
                                  MapasEmMemoria, PagamentosEmMemoria, ProcessadosEmMemoria,
                                  RepositorioEmMemoria, SalasEmMemoria, SessoesEmMemoria)

ok = 0


def conferir(condicao, mensagem):
    global ok
    if not condicao:
        raise AssertionError(mensagem)
    ok += 1
    print("  ok ·", mensagem)


class Ecossistema:
    """Todos os contextos ligados em memória; os comandos da orquestração são entregues na hora."""

    def __init__(self, recusar_valores=()):
        self.eventos = EventosEmMemoria()
        self.filmes, self.sessoes = FilmesEmMemoria(), SessoesEmMemoria()
        self.salas = SalasEmMemoria(Sala("sala-1", 4, ("F7", "F8", "F9", "F10")))
        self.compras, self.pagamentos, self.mapas = ComprasEmMemoria(), PagamentosEmMemoria(), MapasEmMemoria()
        self.gateway, self.agenda, self.comandos = GatewayFalso(set(recusar_valores)), AgendaEmMemoria(), ComandosEmMemoria()
        acl = GestaoFilmesLocal(self.sessoes)
        self.criar = CriarCompra(self.compras, self.eventos, acl)
        self.reservar = ReservarAssentos(self.compras, self.eventos, acl)
        self.confirmar = ConfirmarCompra(self.compras, self.eventos)
        self.cancelar = CancelarCompra(self.compras, self.eventos)
        self.conduzir = ConduzirCompra(RepositorioEmMemoria(), self.compras, self.comandos, self.agenda,
                                       self.confirmar, ConcluirCompra(self.compras, self.eventos), self.cancelar)
        self.aprovar = AprovarPagamento(self.pagamentos, self.gateway, self.eventos, ProcessadosEmMemoria())
        self.estornar = EstornarPagamento(self.pagamentos, self.gateway, self.eventos)
        self.emitir = EmitirIngressos(self.mapas, self.eventos)
        self.cadastrar = CadastrarFilme(self.filmes, self.eventos)
        self.programar = ProgramarSessao(self.filmes, self.salas, self.sessoes, self.eventos)

    async def entregar(self):
        """Leva cada resultado à orquestração e cada comando ao contexto que o executa."""
        lidos = 0
        while lidos < len(self.eventos.publicados) or self.comandos.enviados:
            while lidos < len(self.eventos.publicados):
                evento, corr = self.eventos.publicados[lidos]
                lidos += 1
                if evento.tipo in ("AssentosReservados", "ReservaRecusada", "PagamentoAprovado",
                                   "PagamentoRecusado", "IngressosEmitidos", "EmissaoRecusada"):
                    await self.conduzir.executar(evento.tipo, evento.kind, evento.dados(), corr)
            while self.comandos.enviados:
                destino, tipo, dados, corr = self.comandos.enviados.pop(0)
                if tipo == "AprovarPagamento":
                    await self.aprovar.executar(dados["compraId"], dados["valor"], chave=f"{corr}:{tipo}", correlacao=corr)
                elif tipo == "EmitirIngressos":
                    await self.emitir.executar(dados["compraId"], dados["sessaoId"], dados["assentos"], corr)
                elif tipo == "EstornarPagamento":
                    await self.estornar.executar(dados["compraId"], corr)


async def principal():
    print("Gestão de Filmes")
    e = Ecossistema()
    filme = await e.cadastrar.executar("Planeta Areia", "Lia Moreno...", 155, "14")
    sessao = await e.programar.executar(filme.id, "sala-1", datetime(2026, 7, 2, 20, tzinfo=timezone.utc), 3000)
    conferir(e.eventos.tipos() == ["FilmeCadastrado", "SessaoProgramada"], "cadastro e programação publicam os eventos")

    print("Compra: caminho feliz")
    compra = await e.criar.executar("cliente-1", sessao.id, cpf="123", correlacao="c-1")
    await e.reservar.executar(compra.id, ["F7", "F8"], meias=1, correlacao="c-1")
    await e.entregar()
    c = await e.compras.por_id(compra.id)
    conferir(c.situacao.value == "CONCLUIDA", "a compra termina concluída")
    conferir(c.valor == Dinheiro(4500), "uma inteira e uma meia: R$ 45,00")
    conferir(e.eventos.tipos()[2:] == ["CompraCriada", "AssentosReservados", "PagamentoAprovado",
                                        "CompraConfirmada", "IngressosEmitidos", "CompraConcluida"],
             "a orquestração conduz reserva, pagamento, emissão e conclusão")
    ingressos = (await e.mapas.por_id(sessao.id)).da_compra(compra.id)
    conferir(len(ingressos) == 2 and len(e.agenda.prazos) == 2, "dois ingressos emitidos e um prazo por etapa")
    conferir((await e.pagamentos.da_compra(compra.id)).transacao.codigo_autorizacao.startswith("AUT-"),
             "o pagamento guarda a transação")

    print("Compensação: emissão recusada")
    outra = await e.criar.executar("cliente-2", sessao.id, correlacao="c-2")
    await e.reservar.executar(outra.id, ["F7"], correlacao="c-2")     # F7 já emitido para a primeira compra
    await e.entregar()
    conferir((await e.compras.por_id(outra.id)).situacao.value == "CANCELADA", "a compra é cancelada")
    conferir((await e.pagamentos.da_compra(outra.id)).situacao.value == "ESTORNADO", "o pagamento é estornado")
    recusa = next(ev for ev, _ in e.eventos.publicados if ev.tipo == "EmissaoRecusada")
    conferir(recusa.kind == "error" and recusa.code == "ASSENTOS_INDISPONIVEIS", "a recusa é um kind: error com o código")

    print("Compensação: pagamento recusado")
    e2 = Ecossistema(recusar_valores={3000})
    s2 = await e2.programar.executar((await e2.cadastrar.executar("X", "x", 90, "L")).id, "sala-1",
                                     datetime(2026, 7, 3, tzinfo=timezone.utc), 3000)
    c2 = await e2.criar.executar("cliente-3", s2.id, correlacao="c-3")
    await e2.reservar.executar(c2.id, ["F9"], correlacao="c-3")
    await e2.entregar()
    conferir((await e2.compras.por_id(c2.id)).situacao.value == "CANCELADA" and not e2.gateway.estornos,
             "recusa do pagamento cancela a compra sem estorno")

    print("Regras do modelo")
    c3 = Compra.criar("cliente", "s")
    try:
        c3.reservar_assentos(["F7", "F7"], Dinheiro(100))
        conferir(False, "assento repetido")
    except AssentosIndisponiveis:
        conferir(True, "assento repetido é recusado")
    await e.reservar.executar((await e.criar.executar("c", sessao.id)).id, ["F8", "F8"], correlacao="c-4")
    conferir(e.eventos.publicados[-1][0].tipo == "ReservaRecusada", "o caso de uso transforma a regra em ReservaRecusada")
    try:
        await e.criar.executar("c", "sessao-inexistente")
        conferir(False, "sessão inexistente")
    except SessaoNaoEncontrada:
        conferir(True, "sessão inexistente é recusada")

    print("Idempotência e concorrência")
    antes = len(e.gateway.cobrancas)
    await e.aprovar.executar(compra.id, 4500, chave="c-1:AprovarPagamento", correlacao="c-1")
    conferir(len(e.gateway.cobrancas) == antes, "o mesmo comando de pagamento não cobra duas vezes")
    a, b = await e.compras.por_id(compra.id), await e.compras.por_id(compra.id)
    await e.compras.salvar(a)
    try:
        await e.compras.salvar(b)
        conferir(False, "conflito de versão")
    except ConflitoDeVersao:
        conferir(True, "duas gravações da mesma versão: a segunda falha")
    await e.emitir.executar(compra.id, sessao.id, ["F7", "F8"])
    conferir(len((await e.mapas.por_id(sessao.id)).da_compra(compra.id)) == 2, "reemitir a mesma compra não duplica ingressos")

    print("Pagamento assíncrono e webhook")
    p = await e.aprovar.executar("compra-x", 1000, chave="k-x", correlacao="c-x", callback_do_gateway="http://carrinho/webhooks/gateway")
    conferir(p.situacao.value == "PENDENTE", "com callback, o pagamento fica pendente")
    await RegistrarResultado(e.pagamentos, e.eventos).executar(p.id, RespostaDoGateway(True, "AUT-1"))
    conferir(e.eventos.publicados[-1][0].tipo == "PagamentoAprovado", "o webhook registra o resultado e publica")

    print("Sessão cancelada")
    c5 = await e.criar.executar("c5", sessao.id)
    await CancelarSessao(e.sessoes, e.eventos).executar(sessao.id, "PROJETOR_QUEBRADO")
    n = await CancelarComprasSessao(e.compras, e.eventos).executar(sessao.id)
    conferir((await e.compras.por_id(c5.id)).situacao.value == "CANCELADA" and n >= 1, "as compras em andamento são canceladas")
    conferir(await CancelarIngressos(e.mapas, e.eventos).executar(compra.id) == 2, "os ingressos da compra são cancelados")

    print("Event Sourcing")
    eventos_da_compra = [(ev.tipo, ev.dados()) for ev, _ in e.eventos.publicados if getattr(ev, "compra_id", None) == compra.id
                         and ev.tipo.startswith(("Compra", "Assentos"))]
    reconstruida = Compra.reconstruir(eventos_da_compra)
    original = await e.compras.por_id(compra.id)
    conferir(reconstruida.situacao == original.situacao and reconstruida.itens == original.itens,
             "a compra reconstruída dos eventos tem o mesmo estado")

    print(f"{ok} verificações, todas passaram")


if __name__ == "__main__":
    asyncio.run(principal())
