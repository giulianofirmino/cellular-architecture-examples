"""Entradas da Emissão de Ingressos sobre o EventStoreDB: as duas formas de dividir os consumidores."""
from __future__ import annotations

from comum.eventstore import dados, hash_estavel

from nosso_cinema.emissao_ingressos.aplicacao.coreografia import GuardarReserva


class AssinaturaPersistente:
    """O servidor divide as compras entre as instâncias do grupo (persistent subscription, Pinned)."""

    def __init__(self, eventstore, guardar: GuardarReserva):
        self.eventstore, self.guardar = eventstore, guardar

    async def criar_grupo(self):
        # [livro:65]
        await self.eventstore.create_subscription_to_stream("emissao-ingressos", "$ce-compra",
                                                            resolve_links=True, consumer_strategy="Pinned")
        # [/livro:65]

    # [livro:65]
    # cada instância da Emissão de Ingressos: recebe as compras dos buckets que o líder lhe atribuiu
    async def executar(self):
        assinatura = await self.eventstore.read_subscription_to_stream("emissao-ingressos", "$ce-compra")
        async for evento in assinatura:
            await self.tratar(evento)
            await assinatura.ack(evento)           # confirma só esta mensagem; as outras compras seguem
    # [/livro:65]

    async def tratar(self, evento):
        if evento.type == "CompraCriada":
            d = dados(evento)
            await self.guardar.executar(d["compraId"], d["sessaoId"], d["assentos"])


class AssinaturaDividida(AssinaturaPersistente):
    """A divisão no cliente: cada instância lê tudo, em ordem, e trata só as compras do seu hash."""

    def __init__(self, eventstore, guardar: GuardarReserva, instancia: int, instancias: int, checkpoints):
        super().__init__(eventstore, guardar)
        self.instancia, self.instancias, self.checkpoints = instancia, instancias, checkpoints

    # [livro:66]
    async def executar(self):
        async for evento in await self.eventstore.subscribe_to_all(
                commit_position=await self.checkpoints.ler(self.instancia),
                filter_include=[r"compra-.*"], filter_by_stream_name=True):
            if hash_estavel(evento.stream_name) % self.instancias != self.instancia:
                continue                                        # apenas as compras desta instância
            await self.tratar(evento)
            await self.checkpoints.salvar(self.instancia, evento.commit_position)
    # [/livro:66]
