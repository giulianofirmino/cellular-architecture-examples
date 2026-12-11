"""Adaptadores do Enricher: lê `compras_eventos`, busca o cliente no MongoDB e grava a compra enriquecida."""
import os

from comum.kafka import consumidor, producer

from ..modelo.enriquecimento import enriquecer

try:
    from motor.motor_asyncio import AsyncIOMotorClient
except ImportError:                                    # pip install motor
    AsyncIOMotorClient = None


def clientes():
    return AsyncIOMotorClient(os.environ.get("MONGO", "mongodb://mongo:27017")).cinema.clientes


# [livro:170]
async def executar(clientes):
    async for msg in consumidor("compras_eventos", grupo="enricher-compras"):
        cliente = await clientes.find_one({"_id": msg.value["clienteId"]}) or {}
        await producer.send_and_wait("compras_enriquecidas", key=msg.key, value=enriquecer(msg.value, cliente))
# [/livro:170]
