"""Adaptador da Detecção de Fraudes (Inference Cell): só emite alertas."""
from signals import Cell, SignalClient


async def conectar() -> SignalClient:
    return await SignalClient.connect(Cell.named("deteccao-fraudes").in_group("Vendas").emits("FraudeDetectada"))
