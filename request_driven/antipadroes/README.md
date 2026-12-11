# Antipadrões

O que o livro mostra para explicar o problema, antes da solução. Não faz parte das aplicações e
não deve ser reaproveitado:

- `polling_pagamento.py`: perguntar de tempos em tempos, em vez de receber o callback.
- `n_mais_1.py`: uma chamada por item, em vez da consulta em lote.
- `reserva_encadeada.py`: falsa autonomia, cada serviço chamando o próximo.
