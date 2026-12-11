"""Acknowledgment Strategies: trecho do livro, ilustrativo."""
# contexto: consumidor, guardar, json
# [livro]
async def ao_receber(msg, contexto):
    await guardar.executar(json.loads(msg.body))                      # processa primeiro
    await consumidor.store_offset("compra-ingressos.outbound", "emissao-ingressos",
                                  contexto.offset)                    # depois: pelo menos uma vez
# [/livro]
