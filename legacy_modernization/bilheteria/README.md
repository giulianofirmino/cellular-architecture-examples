# Bilheteria modernizada (LeMoM)

Exemplo do capítulo Legacy Modernization Method: a bilheteria em COBOL/DB2 remodelada em Signal-Driven.

- `bfmf_rotas.py`: as rotas do venda-bilheteria-bfmf e o sinal que cada uma emite.
- `sagas.py`: as sagas da venda, do cancelamento e da programação, com os passos e as compensações.
- `vas.py`: os VAS Consulta de Vendas e Ocupação de Sessões, montados a partir dos eventos.
- `testes.py`: roda as sagas em memória (`python -m legacy_modernization.bilheteria.testes`).

Os sinais trafegam pelo mesmo Signal Stream de `signal_driven`; aqui, para o exemplo rodar sozinho,
um barramento em memória entrega cada sinal a quem declarou interesse nele.
