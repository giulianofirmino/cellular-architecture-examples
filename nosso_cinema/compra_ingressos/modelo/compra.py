"""Compra: a raiz do agregado da Compra de Ingressos.

Guarda a sessão e o cliente só pelo identificador (regras de Vernon) e protege as invariantes:
os assentos de uma compra não se repetem, só uma compra criada pode reservar, só uma compra
com assentos reservados pode ser confirmada (pagamento aprovado), só uma confirmada pode ser
concluída (ingressos emitidos), e uma compra encerrada não muda mais.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from nosso_cinema.comum.modelo import Agregado, Dinheiro, RegraDeNegocio, agora, novo_id

from .eventos import (AssentosReservados, CompraCancelada, CompraConcluida, CompraConfirmada,
                      CompraCriada, CompraExpirada, CompraSuspensa)


class Situacao(str, Enum):
    CRIADA = "CRIADA"
    ASSENTOS_RESERVADOS = "ASSENTOS_RESERVADOS"
    CONFIRMADA = "CONFIRMADA"
    CONCLUIDA = "CONCLUIDA"
    CANCELADA = "CANCELADA"
    EXPIRADA = "EXPIRADA"
    SUSPENSA = "SUSPENSA"


ENCERRADAS = {Situacao.CONCLUIDA, Situacao.CANCELADA, Situacao.EXPIRADA}


class TipoDeIngresso(str, Enum):
    INTEIRA = "INTEIRA"
    MEIA = "MEIA"


@dataclass(frozen=True)
class ItemDaCompra:
    """Um ingresso, com o assento e o tipo, ou um produto da bomboniere, com o valor praticado."""
    valor: Dinheiro
    assento: str | None = None                  # "F7": fila F, número 7
    tipo: TipoDeIngresso | None = None
    produto_id: str | None = None


class AssentosIndisponiveis(RegraDeNegocio):
    codigo = "ASSENTOS_INDISPONIVEIS"


class CompraNaoPodeSerConfirmada(RegraDeNegocio):
    codigo = "COMPRA_NAO_PODE_SER_CONFIRMADA"


# [livro:camada_modelo]
class ClassificacaoIndicativa(RegraDeNegocio):
    codigo = "CLASSIFICACAO_INDICATIVA"


def verificar_classificacao(idade: int | None, classificacao: str) -> None:
    """Regra do domínio: o cliente precisa ter a idade mínima da classificação do filme."""
    if idade is not None and classificacao != "L" and idade < int(classificacao):
        raise ClassificacaoIndicativa(f"filme para maiores de {classificacao} anos")
# [/livro:camada_modelo]


class CompraEncerrada(RegraDeNegocio):
    codigo = "COMPRA_ENCERRADA"


@dataclass
class Compra(Agregado):
    id: str
    cliente_id: str
    sessao_id: str
    cpf: str | None = None
    itens: list[ItemDaCompra] = field(default_factory=list)
    situacao: Situacao = Situacao.CRIADA

    @staticmethod
    def criar(cliente_id: str, sessao_id: str, cpf: str | None = None, id: str | None = None) -> Compra:
        compra = Compra(id=id or novo_id(), cliente_id=cliente_id, sessao_id=sessao_id, cpf=cpf)
        compra.registrar(CompraCriada(compra.id, cliente_id, sessao_id, cpf))
        return compra

    @property
    def assentos(self) -> list[str]:
        return [i.assento for i in self.itens if i.assento]

    @property
    def valor(self) -> Dinheiro:
        return sum((i.valor for i in self.itens), Dinheiro(0))

    def reservar_assentos(self, assentos: list[str], preco: Dinheiro, meias: int = 0,
                          ocupados: set[str] = frozenset()) -> AssentosReservados:
        self._em_andamento()
        if self.situacao != Situacao.CRIADA:
            raise AssentosIndisponiveis("a compra já tem assentos reservados")
        if not assentos or len(set(assentos)) != len(assentos):
            raise AssentosIndisponiveis("assentos repetidos ou vazios")
        if conflito := sorted(set(assentos) & set(ocupados)):
            raise AssentosIndisponiveis(f"assentos já ocupados: {', '.join(conflito)}")
        for n, assento in enumerate(assentos):
            meia = n < meias
            self.itens.append(ItemDaCompra(valor=preco.metade() if meia else preco, assento=assento,
                                           tipo=TipoDeIngresso.MEIA if meia else TipoDeIngresso.INTEIRA))
        self.situacao = Situacao.ASSENTOS_RESERVADOS
        ingressos = [{"assento": i.assento, "tipo": i.tipo.value, "valor": i.valor.centavos} for i in self.itens]
        return self.registrar(AssentosReservados(self.id, self.sessao_id, list(assentos), self.valor.centavos, ingressos))

    def confirmar(self) -> CompraConfirmada:
        if self.situacao != Situacao.ASSENTOS_RESERVADOS:
            raise CompraNaoPodeSerConfirmada(f"compra {self.id} está {self.situacao.value}")
        self.situacao = Situacao.CONFIRMADA
        return self.registrar(CompraConfirmada(self.id, self.cliente_id, self.sessao_id, self.assentos,
                                               self.valor.centavos))

    def concluir(self) -> CompraConcluida:
        if self.situacao != Situacao.CONFIRMADA:
            raise CompraNaoPodeSerConfirmada(f"compra {self.id} está {self.situacao.value}")
        self.situacao = Situacao.CONCLUIDA
        return self.registrar(CompraConcluida(self.id))

    def cancelar(self, motivo: str) -> CompraCancelada:
        self._em_andamento()
        self.situacao = Situacao.CANCELADA
        return self.registrar(CompraCancelada(self.id, self.sessao_id, self.assentos, motivo))

    def expirar(self) -> CompraExpirada:
        if self.situacao not in (Situacao.CRIADA, Situacao.ASSENTOS_RESERVADOS):
            raise CompraEncerrada(f"compra {self.id} está {self.situacao.value}")
        self.situacao = Situacao.EXPIRADA
        return self.registrar(CompraExpirada(self.id, self.sessao_id, self.assentos, agora()))

    def suspender(self, motivo: str) -> CompraSuspensa:
        self._em_andamento()
        self.situacao = Situacao.SUSPENSA
        return self.registrar(CompraSuspensa(self.id, motivo))

    def _em_andamento(self) -> None:
        if self.situacao in ENCERRADAS:
            raise CompraEncerrada(f"compra {self.id} está {self.situacao.value}")

    # [livro:compra_aplicar]
    # Event Sourcing: o estado da compra é a sequência dos seus eventos
    @staticmethod
    def reconstruir(eventos: list[tuple[str, dict]]) -> Compra | None:
        compra = None
        for tipo, dados in eventos:
            compra = Compra.aplicar(compra, tipo, dados)
        return compra

    @staticmethod
    def aplicar(compra: Compra | None, tipo: str, d: dict) -> Compra | None:
        match tipo:
            case "CompraCriada":
                return Compra(id=d["compraId"], cliente_id=d["clienteId"], sessao_id=d["sessaoId"], cpf=d.get("cpf"),
                              versao=1)
            case "AssentosReservados":
                compra.itens = [ItemDaCompra(Dinheiro(i["valor"]), i["assento"], TipoDeIngresso(i["tipo"]))
                                for i in d["ingressos"]]
                compra.situacao = Situacao.ASSENTOS_RESERVADOS
            # [so:compra_aplicar]
            # ... CompraConfirmada, CompraConcluida, CompraCancelada e as demais só mudam a situação
            # [/so]
            # [sem:compra_aplicar]
            case "CompraConfirmada":
                compra.situacao = Situacao.CONFIRMADA
            case "CompraConcluida":
                compra.situacao = Situacao.CONCLUIDA
            case "CompraCancelada":
                compra.situacao = Situacao.CANCELADA
            case "CompraExpirada":
                compra.situacao = Situacao.EXPIRADA
            case "CompraSuspensa":
                compra.situacao = Situacao.SUSPENSA
            # [/sem]
            case _:
                return compra                    # eventos desconhecidos não mudam o estado
        compra.versao += 1 if tipo != "CompraCriada" else 0
        return compra
    # [/livro:compra_aplicar]
