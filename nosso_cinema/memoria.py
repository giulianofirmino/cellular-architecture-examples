"""Adaptadores em memória de todas as portas do núcleo.

Servem para os testes e para rodar o Nosso Cinema inteiro num processo, sem infraestrutura.
Cada arquitetura troca estes adaptadores pelos seus (PostgreSQL, Kafka, EventStoreDB...).
"""
from __future__ import annotations

from nosso_cinema.carrinho_compras.aplicacao import RespostaDoGateway
from nosso_cinema.comum.memoria import ComandosEmMemoria, EventosEmMemoria, RepositorioEmMemoria  # noqa: F401
from nosso_cinema.compra_ingressos.aplicacao import SessaoParaCompra


class ComprasEmMemoria(RepositorioEmMemoria):
    async def da_sessao(self, sessao_id):
        return [c for c in self.todos() if c.sessao_id == sessao_id]

    async def do_cpf(self, cpf):
        return [c for c in self.todos() if c.cpf == cpf]


class PagamentosEmMemoria(RepositorioEmMemoria):
    async def da_compra(self, compra_id):
        return next((p for p in self.todos() if p.compra_id == compra_id), None)

    async def pendentes_do_cpf(self, cpf):
        return [p for p in self.todos() if p.cpf == cpf and p.situacao.value == "PENDENTE"]


class MapasEmMemoria(RepositorioEmMemoria):
    async def da_compra(self, compra_id):
        return next((m for m in self.todos() if m.da_compra(compra_id)), None)


class FilmesEmMemoria(RepositorioEmMemoria):
    async def em_cartaz(self):
        return self.todos()


class SessoesEmMemoria(RepositorioEmMemoria):
    async def do_filme(self, filme_id):
        return [s for s in self.todos() if s.filme_id == filme_id]


class SalasEmMemoria:
    def __init__(self, *salas):
        self.salas = {s.id: s for s in salas}

    async def por_id(self, id):
        return self.salas.get(id)


class GestaoFilmesLocal:
    """ACL da Compra para a Gestão de Filmes no mesmo processo (monólito modular)."""

    def __init__(self, sessoes: SessoesEmMemoria):
        self.sessoes = sessoes

    async def sessao(self, sessao_id):
        s = await self.sessoes.por_id(sessao_id)
        if s is None or s.cancelada:
            return None
        return SessaoParaCompra(s.id, s.preco, frozenset(s.ocupados))


class GatewayFalso:
    """Gateway de pagamento de teste: aprova tudo, menos os valores da lista de recusa."""

    def __init__(self, recusar: set[int] = frozenset()):
        self.recusar, self.cobrancas, self.estornos, self.chaves = recusar, [], [], set()

    async def cobrar_agora(self, pagamento, idempotency_key):
        if idempotency_key not in self.chaves:
            self.chaves.add(idempotency_key)
            self.cobrancas.append(pagamento.id)
        aprovado = pagamento.valor.centavos not in self.recusar
        return RespostaDoGateway(aprovado, "AUT-" + pagamento.id[:6] if aprovado else None)

    async def cobrar(self, pagamento, callback, idempotency_key):
        self.chaves.add(idempotency_key)
        self.cobrancas.append(pagamento.id)

    async def estornar(self, pagamento):
        self.estornos.append(pagamento.id)


class ProcessadosEmMemoria:
    def __init__(self):
        self.chaves = set()

    async def existe(self, chave):
        return chave in self.chaves

    async def registrar(self, chave, expira_em):
        self.chaves.add(chave)


class AgendaEmMemoria:
    def __init__(self):
        self.prazos = []

    async def agendar(self, correlacao, compra_id, em):
        self.prazos.append((correlacao, compra_id, em))
