# Nosso Cinema — exemplos do livro *Cellular Architecture*

O Nosso Cinema implementado em cada arquitetura do livro, em Python 3.11+, sem framework.
Todas as aplicações seguem as camadas do livro (O núcleo da célula): **adaptadores**,
**aplicação** e **modelo**, com as dependências sempre de fora para dentro.

## Links

| | |
|---|---|
| Livro na Mercado Books (gratuito) | https://mercadobooks.com.br/cellular-architecture |
| Ler online (modo livro) | https://mercadobooks.com.br/cellular-architecture/ler |
| Ler online (rolagem) | https://mercadobooks.com.br/cellular-architecture/rolagem |
| Artigos do autor no Medium | https://medium.com/@giulianofirmino |
| signal-driven-fabric (Signal Stream de referência) | *a definir* |

## Começar em três comandos

Precisa só do [Docker](https://docs.docker.com/get-docker/) (com o Compose 2.20 ou mais novo) e do Python 3.9+.

```
python cinema.py doutor               # confere o Docker e o Compose
python cinema.py subir event_driven   # sobe a arquitetura (ou rode só `python cinema.py` e escolha no menu)
python cinema.py testar event_driven  # verificação dos exemplos e testes da arquitetura
```

Com a arquitetura no ar:

- **http://localhost:8101, 8102...**: cada serviço no seu próprio contêiner (`/_saude` mostra a situação dele);
- **http://localhost:8080**: o portal com a documentação das APIs de todos os serviços (OpenAPI no Swagger UI,
  AsyncAPI e gRPC), que funciona sem internet.

## Um compose por arquitetura, um contêiner por serviço

A fragmentação do livro vale também para o laboratório. Cada arquitetura tem, na sua própria pasta:

- **`compose.yaml`**: a infraestrutura que a arquitetura usa (estendida de `infra/servicos.yaml`), **um contêiner por
  serviço**, cada um com a sua imagem e a sua porta, o portal de docs e o contêiner de testes;
- **`Dockerfile`**: um estágio `base` (Python, as bibliotecas da arquitetura, o núcleo comum `nosso_cinema/` e
  `comum/`, e o runtime do laboratório) e **um estágio por serviço**, que copia só o código daquele serviço e os
  arquivos que ele importa de fora da sua pasta (a biblioteca `signals`, os stubs gRPC, os módulos de agentes...).
  O estágio `testes` copia o repositório inteiro, para verificar os exemplos e rodar os testes.

```
event_driven/
├── compose.yaml        postgres, mongo, kafka, eventstoredb, rabbitmq + 16 serviços + docs + testes
├── Dockerfile          base + um estágio por serviço (compra-ingressos, emissao-ingressos, bff...) + testes
├── compra_ingressos/   o código de cada serviço
├── emissao_ingressos/
└── ...
```

Direto pelo Docker Compose, sem a CLI:

```
docker compose -f event_driven/compose.yaml up -d --build          # sobe
docker compose -f event_driven/compose.yaml run --rm testes        # testa
docker compose -f event_driven/compose.yaml down                   # para
```

Os `compose.yaml` e `Dockerfile` são gerados por `laboratorio/gerar_compose.py` a partir de
`laboratorio/arquiteturas.json` (o manifesto: os serviços de cada arquitetura, a pasta e a porta de cada um). As
dependências de cada imagem são descobertas seguindo os imports do serviço. Para mudar um serviço, edite o
manifesto e rode `python cinema.py gerar`.

### O que cada contêiner de serviço faz

Ao subir, o contêiner importa os módulos da sua aplicação e se apresenta:

| Rota | O que responde |
|---|---|
| `GET /_saude` | a situação do serviço, os módulos carregados e o que ainda está pendente |
| `GET /openapi.json` | o contrato HTTP do serviço |
| `GET /asyncapi.json` | o contrato de mensagens ou sinais (`?n=2`... quando há mais de um) |
| `GET /_rotas` | as rotas registradas |
| `GET /docs` | redireciona para a página do serviço no portal |
| as rotas do serviço | **executando**: chamam os casos de uso de verdade; **contrato**: respondem `501` com o arquivo e a linha da rota |

Hoje o Monolithic executa de verdade. Nos outros serviços, o contêiner sobe com o contrato: a topologia, as portas e
o caminho de cada chamada já estão no ar, e as aplicações passam a executar serviço por serviço (cada uma ganha a
sua composição e o campo `executavel` no manifesto).

## A CLI `cinema`

`cinema.py` só monta e roda os comandos do Docker Compose (e mostra cada um antes de rodar). Só usa a biblioteca
padrão do Python, então roda igual no Windows, no macOS e no Linux.

| Comando | O que faz |
|---|---|
| `python cinema.py` | menu interativo: escolha a arquitetura e a ação |
| `python cinema.py listar` | as arquiteturas, os serviços de cada uma, as portas e a situação |
| `python cinema.py subir <arquitetura>` | infraestrutura + um contêiner por serviço + portal (`--sem-portal`, `--sem-build`) |
| `python cinema.py subir signal_driven --broker kafka` | o broker do Signal Stream: `nats` (padrão), `kafka` ou `rabbit-stream` |
| `python cinema.py status` | o que está no ar, com as portas |
| `python cinema.py logs <arquitetura> [serviço]` | logs de todos, ou de um serviço (`compra-ingressos`, `kafka`, `nats`...) |
| `python cinema.py testar <arquitetura>` | verificação dos exemplos e testes, no contêiner de testes |
| `python cinema.py shell <arquitetura> [serviço]` | um terminal no contêiner de testes, ou no de um serviço |
| `python cinema.py descer [<arquitetura>]` | para tudo (`--limpar` apaga também os dados; `--todas`) |
| `python cinema.py docs` | regera a documentação das APIs em `docs/api` |
| `python cinema.py gerar` | regera os `compose.yaml` e `Dockerfile` das arquiteturas |
| `python cinema.py portal` | sobe só o portal de docs |
| `python cinema.py doutor` | confere o Docker, o Compose, as portas e as chaves de API |

Uma arquitetura por vez: as portas se repetem entre as arquiteturas, então `subir` para a que estiver no ar antes.
Cada arquitetura é um projeto do Compose (`cinema-event-driven`, por exemplo), com a sua rede e os seus volumes.

## As arquiteturas

| Arquitetura | Pasta | Serviços | Portas | Infraestrutura |
|---|---|---|---|---|
| Monolithic | `monolithic` | 1 (o monólito, **executando**) | 8101 | — |
| Microservice | `microservice` | 2 | 8101–8102 | PostgreSQL, MongoDB, Redis |
| Micro Frontends | `micro_frontends` | 1 (o shell) | 8101 | — |
| Request-Driven | `request_driven` | 9 | 8101–8109 | PostgreSQL |
| Event-Driven | `event_driven` | 16 | 8101–8116 | PostgreSQL, MongoDB, Kafka, EventStoreDB, RabbitMQ |
| Command-Driven | `command_driven` | 10 | 8101–8110 | PostgreSQL, EventStoreDB, RabbitMQ |
| Message-Driven | `message_driven` | 11 | 8101–8111 | PostgreSQL, MongoDB, Kafka, Schema Registry |
| Signal-Driven | `signal_driven` | 12 | 8101–8112 | **NATS JetStream**, Kafka, RabbitMQ, MongoDB |
| Cellular | `cellular` | 12 | 8101–8112 | PostgreSQL (pgvector), MongoDB, Kafka, EventStoreDB, NATS |
| Agentic | `agentic` | 3 | 8101–8103 | PostgreSQL (pgvector) |
| Streaming | `streaming` | 1 | 8101 | Mosquitto (MQTT) |
| Legacy Modernization | `legacy_modernization` | 1 (a bilheteria) | 8101 | — |

`python cinema.py listar` mostra cada serviço com a porta e a pasta. As pastas que são trechos de padrões do livro
(`comunicacao`, `consultas`, `preparacao`, `latencia`, `antipadroes`, `topologia`, `dimensionamento`...) não viram
contêineres: continuam como exemplos, verificados pelo `verificar.py` e documentados no portal.

### Portas da infraestrutura

| Serviço | Endereço no seu computador |
|---|---|
| PostgreSQL | localhost:5432 (usuário, senha e banco: `cinema`) |
| MongoDB | localhost:27017 |
| Redis | localhost:6379 |
| Kafka | localhost:19092 (dentro dos contêineres: `kafka:9092`) |
| Schema Registry | http://localhost:8081 |
| EventStoreDB | http://localhost:2113 |
| RabbitMQ | localhost:5672 · Streams 5552 · painel http://localhost:15672 (guest/guest) |
| NATS JetStream | localhost:4222 · monitoramento http://localhost:8222 |
| Mosquitto (MQTT) | localhost:1883 |
| Portal de docs | http://localhost:8080 |

Os nomes usados pelo código dos exemplos (`eventstore`, `db-gestao-filmes`, `conhecimento-db`, `nats`...) são
apelidos de rede na infraestrutura: o mesmo código roda nos contêineres sem mudar endereços.

## Testar

### Monolithic: o fluxo da compra, de ponta a ponta

```
python cinema.py subir monolithic
curl localhost:8101/_dados                              # o filme e as sessões criados ao subir, com os IDs
curl -X POST localhost:8101/compras -H 'Content-Type: application/json' \
     -d '{"clienteId": "cliente-1", "sessaoId": "<id da sessão>"}'
curl -X POST localhost:8101/compras/<id da compra>/assentos -d '{"assentos": ["F7", "F8"]}'
curl localhost:8101/compras/<id da compra>
```

Recusas de negócio voltam como `422` com `code` e `message` (por exemplo, `SESSAO_NAO_ENCONTRADA`). O mesmo dá para
fazer pelo portal: em http://localhost:8080/#monolithic, o **Try it out** do Swagger UI chama o contêiner do monólito.

### Os serviços das outras arquiteturas

```
python cinema.py subir request_driven
curl localhost:8101/_saude                   # o BFF: situação, módulos carregados, contratos
curl -X POST localhost:8101/compras -d '{}'  # 501, com o arquivo e a linha da rota no BFF
curl localhost:8104/openapi.json             # o contrato da Compra de Ingressos
```

### Signal-Driven com NATS JetStream

```
python cinema.py subir signal_driven            # o Signal Stream usa o NATS por padrão
python cinema.py testar signal_driven           # inclui o exemplo do NATS JetStream
```

`signal_driven/nats_jetstream/exemplo.py` usa a biblioteca `signals` (`NatsBus` e `NatsInbox`) contra o NATS do
compose. Ele provisiona o stream `SDF_SIGNALS` e os consumidores duráveis da célula, como o Signal Registry faria,
emite `CompraConfirmada` e confere o que o JetStream garante:

- o sinal de alta prioridade é tratado antes dos normais;
- a confirmação sai só depois do tratamento: o sinal que falha volta (`nak`) e é tratado de novo;
- o sinal emitido duas vezes com o mesmo id (`Nats-Msg-Id`) é guardado uma vez só.

Para ver os streams e consumidores: http://localhost:8222/jsz?consumers=true. Para trocar o broker das
células: `python cinema.py subir signal_driven --broker kafka` (ou `rabbit-stream`).

### Os testes de cada arquitetura

`python cinema.py testar <arquitetura>` roda, no contêiner de testes, a verificação dos exemplos da arquitetura e:

| Teste | O que cobre |
|---|---|
| `nosso_cinema/testes/test_nucleo.py` | o fluxo da compra conduzido pela orquestração, com compensações, em memória |
| `microservice/testes/test_escala.py` | os padrões de Scalability de Microservice: stateless, availability-based, load-based, weighted round robin, consistent hashing, geolocation routing e rate limiting |
| `signal_driven/testes/test_signals.py` | os sinais do capítulo (evento, comando, resultado, erro, falha, pergunta, resposta, alerta) |
| `signal_driven/nats_jetstream/exemplo.py` | os sinais no NATS JetStream: prioridade, ack/nak e deduplicação |
| `cellular/testes/test_inteligencia.py` | as células de inteligência |
| `agentic/testes/test_mensageria.py` | a mensageria entre agentes |
| `legacy_modernization/bilheteria/testes.py` | a bilheteria na modernização (LeMoM) |

### Scalability em Microservice

Os padrões de escala da seção Scalability de Microservice Architecture ficam como exemplos, fora
dos contêineres do laboratório:

| Padrão | Arquivo |
|---|---|
| Horizontal Scaling (stateless) | `microservice/compra_ingressos/adaptadores/saida/escolhas.py` |
| Autoscaling | `microservice/compra_ingressos/deploy/autoscaling.yaml` |
| Availability-Based, Load-Based, Weighted Round Robin, Consistent Hashing | `microservice/escala/balanceador.py` |
| Geolocation Routing | `microservice/escala/regioes.py` |
| Liveness e Readiness | `microservice/compra_ingressos/adaptadores/entrada/saude.py` e `deploy/deployment.yaml` |
| Rate Limiting e Throttling | `microservice/escala/limites.py` |

```
python microservice/testes/test_escala.py
```

## Documentação das APIs

Cada serviço tem o seu contrato documentado e gerado do próprio código, para mostrar o caminho de cada teste:

- **OpenAPI 3.1**: as rotas HTTP dos BFFs e serviços (`@app.get`, `@app.post`...), com os parâmetros, os campos do
  corpo, os códigos de resposta e o arquivo e a linha de cada rota;
- **AsyncAPI 3.0**: os canais de cada aplicação (`<contexto>.outbound`, `.inbound`, `.dls`), quem publica e quem
  consome, com o envelope CloudEvents e o schema de cada evento de domínio; em Signal-Driven e Cellular, os sinais
  que cada célula emite e recebe, como declarados para o Signal Registry;
- **gRPC**: os serviços, RPCs e mensagens de cada `.proto`, e quais serviços os oferecem e quais os consomem;
- **chamadas de saída**: as chamadas HTTP que cada serviço faz a outros (como a Compra chamando a Gestão de Filmes).

No portal, a visão geral de cada serviço reúne a pasta, a porta, a situação, os contratos e as ligações com os
outros serviços. Os trechos de padrões aparecem à parte, como exemplos.

Para navegar: http://localhost:8080 (sobe junto com a arquitetura, ou só ele com `python cinema.py portal`). Cada
serviço também publica o seu contrato no próprio contêiner (`/openapi.json` e `/asyncapi.json`).
Para ler no GitHub: [docs/api](docs/api/README.md). Depois de mudar o código, regere com `python cinema.py docs`
e recarregue o portal. O gerador é `laboratorio/gerar_docs.py`, e os documentos passam na validação dos schemas
oficiais do OpenAPI e da AsyncAPI.

## Estrutura

```
exemplos/
├── cinema.py               a CLI do laboratório
├── infra/servicos.yaml     a infraestrutura de referência e o portal, definidos uma vez; cada compose estende daqui
├── laboratorio/            o manifesto das arquiteturas e dos serviços, o runtime de cada contêiner (servico.py e
│                           servidor.py), o monólito executando, os testes e os geradores das docs e dos composes
├── docs/                   o portal (index.html e Dockerfile) e as docs geradas (api/)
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
├── monolithic/             cada arquitetura: compose.yaml, Dockerfile e as aplicações, cada uma com adaptadores/entrada e
├── microservice/           adaptadores/saida sobre o núcleo; as aplicações de entrega, de
├── micro_frontends/        inteligência e de dados têm também o seu modelo/ e aplicacao/
├── agentic/                arquiteturas agênticas com LangChain, LangGraph e CrewAI: workflows, agente
│                           de conversação com RAG, agente de tarefas, supervisor, handoff, crew e MCP
├── request_driven/
├── event_driven/
├── command_driven/
├── message_driven/
├── signal_driven/          as células em sinais, os agentes, a biblioteca signals (Cell, Signal,
│                           SignalClient), cópia da do signal-driven-fabric, e o exemplo nats_jetstream/
├── cellular/               um tipo de célula por pasta, um módulo de adaptadores por estilo
├── livro.json              de que trechos de que arquivos sai cada bloco do livro
├── livro_novos.json        exemplos acrescentados a seções que não tinham código
└── verificar.py            confere todos os exemplos
```

Além do Python, alguns exemplos são configurações e trechos de outras ferramentas:
`micro_frontends/react/` (Module Federation, pacotes versionados e hidratação em React),
`request_driven/gateway/kong.yaml` (o API Gateway) e `message_driven/ksqldb/` (o stream
processing em ksqlDB, com os arquivos de teste).

O Signal Stream completo (Signal Registry, Signal Subscribers e Signal Supervisor) é o do repositório
**signal-driven-fabric**, a implementação de referência do capítulo Signal-Driven. Para rodar as
células de `signal_driven/` e de `cellular/` com o registry, suba o signal-driven-fabric e aponte
`SIGNAL_REGISTRY` para ele (os contêineres recebem a variável: `SIGNAL_REGISTRY=http://... python cinema.py subir signal_driven`).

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

## Verificar sem Docker

```
python verificar.py --importar                 # compila os trechos e importa todos os módulos
python nosso_cinema/testes/test_nucleo.py      # o fluxo da compra, com compensações, em memória
python signal_driven/testes/test_signals.py    # os sinais do capítulo, com um Signal Stream em memória
ARQUITETURA=monolithic SERVICO=monolito PASTA=monolithic EXECUTAVEL=laboratorio.apps.monolithic \
  python -m laboratorio.servidor laboratorio.servico --porta 8101   # o monólito, sem Docker
```
