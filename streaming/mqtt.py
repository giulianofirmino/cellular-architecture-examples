"""MQTT: publicação e assinatura por tópicos, num broker, pensadas para redes instáveis e aparelhos móveis."""
from __future__ import annotations

import json

try:
    import aiomqtt
except ImportError:                                          # pip install -r streaming/requirements.txt
    from agentic import _ausente as aiomqtt   # aceita a construção; falha só no uso

BROKER = "mqtt.nossocinema.com.br"


# [livro:st_mqtt]
async def avisar_cliente(cliente_id: str, compra: dict) -> None:     # no serviço de notificação
    async with aiomqtt.Client(BROKER, port=8883, tls_params=aiomqtt.TLSParameters()) as mqtt:
        await mqtt.publish(f"clientes/{cliente_id}/compras/{compra['compraId']}",
                           json.dumps(compra), qos=1,        # entregue ao menos uma vez
                           retain=True)                      # quem assinar depois recebe a última situação
# [/livro:st_mqtt]


# [livro:topic_mqtt]
async def acompanhar_mapa(sessao_id: str, atualizar) -> None:         # na tela de compra aberta
    async with aiomqtt.Client(BROKER, port=8883, tls_params=aiomqtt.TLSParameters(),
                              clean_session=True) as mqtt:       # sessão limpa: só recebe enquanto está aberta
        await mqtt.subscribe(f"sessoes/{sessao_id}/assentos/+", qos=0)    # +: qualquer assento da sessão
        async for msg in mqtt.messages:
            atualizar(json.loads(msg.payload))                   # reservado ou liberado: redesenha o assento
# [/livro:topic_mqtt]
