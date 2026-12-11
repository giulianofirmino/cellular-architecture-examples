"""Interações em Request-Driven: chamadas síncronas, ou assíncronas com webhook."""
import os

from comum.web import http

URL = {n: os.environ.get(n, f"http://{n.lower().replace('_', '-')}") for n in
       ("CONSULTA_FILMES", "NOTIFICACOES_UI", "COMPRAS", "CHECKOUT", "ATENDIMENTO", "SAGA", "DETECCAO_FRAUDES", "CONHECIMENTO")}
LIMITE = float(os.environ.get("LIMITE_RISCO", "0.8"))


class EntregaEntrega:
    """O Checkout consulta a Consulta de Filmes; o seu Notifier avisa a Notification Cell."""

    # [livro:280]
    async def programacao(self, filme_id):
        return (await http.get(f"{URL['CONSULTA_FILMES']}/programacao/{filme_id}")).json()

    async def notificar(self, compra_id, situacao):                                 # Notifier
        await http.post(f"{URL['NOTIFICACOES_UI']}/notificacoes", json={"compraId": compra_id, "situacao": situacao})
    # [/livro:280]


class EntregaDominio:
    # [livro:281]
    async def reservar_assentos(self, compra_id, assentos):
        await http.post(f"{URL['COMPRAS']}/compras/{compra_id}/assentos",
                        json={"assentos": assentos, "callbackUrl": f"{URL['CHECKOUT']}/webhooks/compras"})
    # [/livro:281]


class EntregaInteligencia:
    # [livro:282]
    async def atender(self, cliente_id, mensagem):
        return (await http.post(f"{URL['ATENDIMENTO']}/atendimento",
                                json={"clienteId": cliente_id, "mensagem": mensagem})).json()["resposta"]
    # [/livro:282]


class DominioDominio:
    """A SAGA chama a Compra de Ingressos e recebe a resposta pelo seu webhook."""

    # [livro:283]
    async def reservar_assentos(self, compra_id, assentos):
        await http.post(f"{URL['COMPRAS']}/compras/{compra_id}/assentos",
                        json={"assentos": assentos, "callbackUrl": f"{URL['SAGA']}/webhooks/etapas"})
    # [/livro:283]


class DominioInteligencia:
    """Indireta: quem chama o domínio (o Checkout) é que consulta o risco antes."""

    # [livro:284]
    async def criar_compra_se_segura(self, cpf, compra):
        score = (await http.post(f"{URL['DETECCAO_FRAUDES']}/risco", json={"cpf": cpf})).json()["score"]
        if score < LIMITE:
            await http.post(f"{URL['COMPRAS']}/compras", json=compra)
    # [/livro:284]


class InteligenciaDominio:
    """As ferramentas do agente, cada uma chamando uma Processing Cell."""

    # [livro:285]
    async def reservar_assentos(self, compra_id, assentos, correlacao=None):
        await http.post(f"{URL['COMPRAS']}/compras/{compra_id}/assentos", json={"assentos": assentos})
    # [/livro:285]


class InteligenciaInteligencia:
    # [livro:286]
    async def trechos(self, mensagem):
        return (await http.get(f"{URL['CONHECIMENTO']}/conhecimento", params={"pergunta": mensagem})).json()
    # [/livro:286]
