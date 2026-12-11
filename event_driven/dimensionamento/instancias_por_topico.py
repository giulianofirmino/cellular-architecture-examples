"""Dimensionamento: uma aplicação que consome N tópicos (paradoxo de escalabilidade)."""

# [livro:novo_topicos]
PARTICOES = {"A": 4, "B": 16, "C": 32}
instancias = max(PARTICOES.values())                         # 32 instâncias, pelo tópico C

topicos_da_instancia = [[t for t, p in PARTICOES.items() if i < p] for i in range(instancias)]
# instâncias 0 a 3: A, B e C · 4 a 15: B e C · 16 a 31: só C
# [/livro:novo_topicos]

if __name__ == "__main__":
    print(topicos_da_instancia[0], topicos_da_instancia[4], topicos_da_instancia[16])
