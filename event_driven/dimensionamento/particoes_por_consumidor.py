"""Dimensionamento: as partições de um tópico pela vazão de cada consumidor (paradoxo de particionamento)."""
from math import ceil

# [livro:novo_particoes]
PICO = 24_000                                        # eventos por segundo no compra-ingressos.outbound
VAZAO = {"analytics": 5_000, "faturamento": 200}     # eventos por segundo que cada instância processa

instancias = {c: ceil(PICO / v) for c, v in VAZAO.items()}   # analytics: 5, faturamento: 120
particoes = max(instancias.values())                         # 120: o consumidor mais lento decide
# [/livro:novo_particoes]

if __name__ == "__main__":
    print(instancias, particoes)
