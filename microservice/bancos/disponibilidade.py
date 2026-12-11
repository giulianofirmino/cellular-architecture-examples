"""Disponibilidade composta e criticidade dos contextos do Nosso Cinema."""
from dataclasses import dataclass


# [livro:db_disponibilidade]
def em_serie(*disponibilidades: float) -> float:
    """Tudo precisa estar no ar: as disponibilidades se multiplicam."""
    total = 1.0
    for d in disponibilidades:
        total *= d
    return total


def em_paralelo(disponibilidade: float, copias: int) -> float:
    """Basta uma cópia no ar: só falha se todas falharem juntas."""
    return 1 - (1 - disponibilidade) ** copias


SERVICO, BANCO, API_GESTAO = 0.9995, 0.999, 0.999

banco_compartilhado = em_serie(SERVICO, BANCO)                 # 99,85%, e o mesmo teto para todos
compra_com_api = em_serie(SERVICO, BANCO, API_GESTAO)          # 99,75%: cada dependência síncrona soma
banco_replicado = em_serie(SERVICO, em_paralelo(BANCO, 2))     # 99,95%: o banco deixa de ser o limite
# [/livro:db_disponibilidade]


# [livro:db_criticidade]
@dataclass(frozen=True)
class Criticidade:
    nivel: int            # 1 = crítico, 2 = importante, 3 = apoio
    slo: float            # disponibilidade prometida
    rpo: str              # quanto dado pode ser perdido
    rto: str              # em quanto tempo o serviço volta
    segregacao: str
    replicacao: str


CRITICIDADE = {
    "compra_ingressos": Criticidade(1, 0.9995, "zero", "minutos", "instância própria",
                                    "réplica síncrona em outra zona, failover automático"),
    "gestao_filmes": Criticidade(2, 0.999, "minutos", "< 1 hora", "instância própria",
                                 "réplica assíncrona"),
    "acumulo_pontos": Criticidade(3, 0.99, "24 horas", "< 1 dia", "esquema em instância compartilhada",
                                  "backup diário"),
}
# [/livro:db_criticidade]
