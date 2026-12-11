"""VAS da bilheteria: modelos de leitura alimentados por eventos, sem consultar os contextos."""
from collections import defaultdict


class ConsultaDeVendas:
    """Montado só a partir de CompraConcluida e CompraCancelada."""
    interesses = ("CompraConcluida", "CompraCancelada")

    def __init__(self):
        self.vendas = {}

    def ao_receber(self, tipo: str, dados: dict) -> None:
        self.vendas[dados["compraId"]] = {"situacao": "concluida" if tipo == "CompraConcluida" else "cancelada", **dados}


class OcupacaoDeSessoes:
    """Compõe a ocupação a partir de AssentosReservados e AssentosLiberados (substitui o BLT060)."""
    interesses = ("AssentosReservados", "AssentosLiberados")

    def __init__(self):
        self.ocupados = defaultdict(set)

    def ao_receber(self, tipo: str, dados: dict) -> None:
        assentos = set(dados["assentos"])
        if tipo == "AssentosReservados":
            self.ocupados[dados["sessaoId"]] |= assentos
        else:
            self.ocupados[dados["sessaoId"]] -= assentos
