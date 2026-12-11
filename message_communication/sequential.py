"""Sequential: trecho do livro, ilustrativo."""
# contexto: consumidor, emitir, eventos_da_sessao, mapa
# [livro]
for mensagem in consumidor:                       # FIFO: offsets 41, 42, 43... de cada partição
    emitir(mensagem)

vistos = set()
for evento in reversed(eventos_da_sessao):          # LIFO: do mais recente para o mais antigo
    if evento.assento not in vistos:
        vistos.add(evento.assento); mapa[evento.assento] = evento.situacao
# [/livro]
