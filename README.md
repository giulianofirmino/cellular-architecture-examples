# Nosso Cinema — exemplos do livro *Cellular Architecture*

O Nosso Cinema implementado em cada arquitetura do livro, em Python 3.11+, sem framework.
Todas as aplicações seguem as camadas do livro (O núcleo da célula): **adaptadores**,
**aplicação** e **modelo**, com as dependências sempre de fora para dentro.

```
exemplos/
├── nosso_cinema/           o núcleo: modelo de domínio e casos de uso de cada contexto,
│   ├── comum/              iguais em todas as arquiteturas
│   ├── gestao_filmes/   ├── modelo/     agregados, eventos e recusas (sem dependências)
│   ├── compra_ingressos/├── aplicacao/  casos de uso e portas (interfaces)
│   ├── carrinho_compras/
│   ├── emissao_ingressos/
│   ├── memoria.py          adaptadores em memória de todas as portas
│   └── testes/             o fluxo da compra inteiro, em memória
├── comum/                  adaptadores técnicos reaproveitados: HTTP, canais, Kafka, EventStoreDB,
│                           caixas de entrada, sinais, resiliência e o marcador pendente(...)
├── monolithic/             cada arquitetura: as aplicações, cada uma com adaptadores/entrada e
├── microservice/           adaptadores/saida sobre o núcleo; as aplicações de entrega, de
├── micro_frontends/        inteligência e de dados têm também o seu modelo/ e aplicacao/
├── agentic/                arquiteturas agênticas com LangChain, LangGraph e CrewAI: workflows, agente
│                           de conversação com RAG, agente de tarefas, supervisor, handoff, crew e MCP
├── request_driven/
├── event_driven/
├── command_driven/
├── message_driven/
├── signal_driven/          as células em sinais, os agentes e a biblioteca signals (Cell, Signal,
│                           SignalClient), cópia da do signal-driven-fabric
├── cellular/               um tipo de célula por pasta, um módulo de adaptadores por estilo
├── infra/compose.yaml      infraestrutura de referência, por perfil
├── livro.json              de que trechos de que arquivos sai cada bloco do livro
├── livro_novos.json        exemplos acrescentados a seções que não tinham código
└── verificar.py            confere todos os exemplos
```

Além do Python, alguns exemplos são configurações e trechos de outras ferramentas:
`micro_frontends/react/` (Module Federation, pacotes versionados e hidratação em React),
`request_driven/gateway/kong.yaml` (o API Gateway) e `message_driven/ksqldb/` (o stream
processing em ksqlDB, com os arquivos de teste).

O Signal Stream (Signal Registry, Signal Subscribers e Signal Supervisor) é o do repositório
**signal-driven-fabric**, a implementação de referência do capítulo Signal-Driven. Para rodar as
células de `signal_driven/` e de `cellular/` com sinais, suba o signal-driven-fabric e aponte
`SIGNAL_REGISTRY` para o seu registry.

## Reaproveitar

Para usar o Nosso Cinema com outra tecnologia, escreva só os adaptadores: implemente as portas
de `nosso_cinema/<contexto>/aplicacao` (repositórios, Eventos, Comandos, Agenda, gateways) e
ligue os casos de uso às suas entradas. O modelo e os casos de uso não mudam. Cada arquitetura
tem um `principal.py` (ou um `montar(...)`) que mostra essa composição.

## Como os trechos do livro saem dos arquivos

O livro mostra trechos dos arquivos, marcados nos próprios módulos:

| Marca | Efeito no livro |
|---|---|
| `# [livro:N]` … `# [/livro:N]` | o trecho do bloco N (ou de um nome, como `reservar_assentos`) |
| `# [livro:M] resumo` dentro de N | em N, o trecho M vira o comentário `# resumo` |
| `# [omitir]` … `# [/omitir]` | vira `...` (`# [omitir: nota]` vira `...  # nota`) |
| `# [omitir@64,109]` | vira `...` só nos trechos 64 e 109 |
| `# [so:3]` … `# [/so]` | linhas que só aparecem no trecho 3 |
| `# [sem:84]` … `# [/sem]` | linhas que não aparecem no trecho 84 |

A primeira linha de cada exemplo no livro é o caminho do arquivo. Quando um exemplo atravessa
camadas, as partes vêm na ordem: adaptador de entrada, caso de uso, modelo, adaptador de saída.

O que ainda depende de infraestrutura externa aparece como `pendente("nome", "o que é")`: o
módulo importa e compila, e ao ser usado avisa exatamente o que falta.

## Verificar

```
python verificar.py --importar                 # compila os trechos e importa todos os módulos
python nosso_cinema/testes/test_nucleo.py      # o fluxo da compra, com compensações, em memória
python signal_driven/testes/test_signals.py    # os sinais do capítulo, com um Signal Stream em memória
```

## Rodar

```
pip install -r <arquitetura>/requirements.txt
docker compose -f infra/compose.yaml --profile <arquitetura> up -d
```
