"""Priority: trecho do livro, ilustrativo."""
# contexto: 
# [livro]
PESOS = {"balcao": 3, "site": 1}

def rodada(filas):                                   # Weighted: 3 do balcão para 1 do site
    for classe, peso in PESOS.items():
        yield from filas[classe].buscar(peso)

def prioridade_efetiva(mensagem, agora):             # Aging: a espera eleva a prioridade
    return mensagem.prioridade + (agora - mensagem.chegada).total_seconds() // 60
# [/livro]
