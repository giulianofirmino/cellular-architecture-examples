"""Modelo de domínio da Compra de Ingressos."""
from .compra import (AssentosIndisponiveis, ClassificacaoIndicativa, Compra, CompraEncerrada, CompraNaoPodeSerConfirmada,
                     ItemDaCompra, Situacao, TipoDeIngresso, verificar_classificacao)
from .eventos import (AssentosReservados, CompraCancelada, CompraConcluida, CompraConfirmada,
                      CompraCriada, CompraExpirada, CompraSuspensa, ReservaRecusada)
from .processo import PRAZO_DA_ETAPA, Decisao, Passo, ProcessoDeCompra
