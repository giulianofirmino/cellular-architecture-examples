"""Saídas do Compositor de Compras: a visão no MongoDB e o publicador das composições fechadas."""
from __future__ import annotations

from datetime import datetime, timezone

from comum.kafka import producer

try:
    from pymongo.errors import DuplicateKeyError
except ImportError:                                    # pip install pymongo
    DuplicateKeyError = Exception

from ...modelo.visao import COMPLETA


class VisoesMongo:
    def __init__(self, visao_compra):
        self.visao = visao_compra                       # coleção do próprio compositor

    # [livro:93]
    async def atualizar(self, compra_id, fonte, campos, versao):
        try:
            await self.visao.update_one(
                {"_id": compra_id, f"versao.{fonte}": {"$not": {"$gte": versao}}},   # evento antigo não regride
                {"$set": {fonte: campos, f"versao.{fonte}": versao}},
                upsert=True)
        except DuplicateKeyError:
            pass                                     # evento obsoleto: o documento já está à frente
    # [/livro:93]

    # [livro:94]
    async def fechar_se_completa(self, compra_id) -> bool:
        resultado = await self.visao.update_one(
            {"_id": compra_id, **COMPLETA},
            {"$set": {"emissao": {"evento": "IngressosProntosEmissao", "em": datetime.now(timezone.utc)}}})
        return resultado.modified_count == 1        # apenas na escrita que completou o documento
    # [/livro:94]


class PublicadorDeComposicoes:
    def __init__(self, visao_compra):
        self.visao = visao_compra

    # [livro:95]
    async def emitir(self, doc):
        await producer.send_and_wait("compras.prontas-emissao", key=doc["_id"],
                                     value={"compraId": doc["_id"], **doc["compra"], **doc["assentos"],
                                            "pagamento": doc["pagamento"]})
        # marca a emissão no MongoDB somente depois do envio
        await self.visao.update_one({"_id": doc["_id"]}, {"$set": {"emissao.emitidoEm": datetime.now(timezone.utc)}})

    async def executar(self):
        # ao iniciar, emite o que ficou pendente: pronto, mas ainda não emitido
        async for doc in self.visao.find({"emissao": {"$exists": True}, "emissao.emitidoEm": {"$exists": False}}):
            await self.emitir(doc)
        # a partir daí, acompanha as composições que forem sendo fechadas
        async with self.visao.watch([{"$match": {"updateDescription.updatedFields.emissao": {"$exists": True}}}],
                                    full_document="updateLookup") as mudancas:
            async for mudanca in mudancas:
                await self.emitir(mudanca["fullDocument"])
    # [/livro:95]
