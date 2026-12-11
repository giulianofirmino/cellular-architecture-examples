"""As sagas da bilheteria: o que no legado era uma unidade de trabalho do DB2 vira passos com compensação."""
from dataclasses import dataclass, field


@dataclass
class Saga:
    nome: str
    passos: list[tuple[str, str]]                 # (comando, evento esperado)
    compensacoes: dict[str, list[str]] = field(default_factory=dict)   # evento de falha -> comandos

    def proximo(self, evento: str) -> str | None:
        """O próximo comando depois de um evento esperado, ou None no fim da saga."""
        esperados = [e for _, e in self.passos]
        if evento not in esperados:
            return None
        i = esperados.index(evento) + 1
        return self.passos[i][0] if i < len(self.passos) else None


VENDA = Saga("venda", [("CriarCompra", "CompraCriada"), ("AprovarPagamento", "PagamentoAprovado"),
                       ("EmitirIngressos", "IngressosEmitidos"), ("ConcluirCompra", "CompraConcluida")],
             {"PagamentoRecusado": ["LiberarAssentos", "CancelarCompra"]})

CANCELAMENTO = Saga("cancelamento", [("CancelarIngressos", "IngressosCancelados"), ("EstornarPagamento", "PagamentoEstornado"),
                                     ("LiberarAssentos", "AssentosLiberados"), ("CancelarCompra", "CompraCancelada")])

PROGRAMACAO = Saga("programação", [("ProgramarSessao", "SessaoProgramada"), ("CriarMapaAssentos", "MapaAssentosCriado")],
                   {"MapaAssentosRecusado": ["DescartarSessao"]})
