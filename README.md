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
python cinema.py doutor              # confere o Docker e o Compose
python cinema.py subir monolithic    # sobe a arquitetura (ou rode só `python cinema.py` e escolha no menu)
python cinema.py logs monolithic     # acompanha a verificação, os testes e a aplicação subindo
```

Com a arquitetura no ar:

- **http://localhost:8000**: a aplicação da arquitetura, quando ela já roda no laboratório (hoje, o Monolithic); nas
  demais, uma página que diz o que está no ar e como testar.
- **http://localhost:8080**: o portal com a documentação das APIs de todas as aplicações (OpenAPI no Swagger UI,
  AsyncAPI e gRPC), que funciona sem internet.

## A CLI `cinema`

`cinema.py` monta e sobe cada arquitetura com o Docker Compose: a infraestrutura que ela usa, o **laboratório**
(um contêiner com Python e as bibliotecas daquela arquitetura, com o código do repositório montado) e o
**portal de docs**. Só usa a biblioteca padrão do Python, então roda igual no Windows, no macOS e no Linux.

| Comando | O que faz |
|---|---|
| `python cinema.py` | menu interativo: escolha a arquitetura e a ação |
| `python cinema.py listar` | as arquiteturas, o que cada uma sobe, os testes e os comandos |
| `python cinema.py subir <arquitetura>` | infraestrutura + laboratório + portal de docs (`--sem-portal`, `--sem-build`) |
| `python cinema.py subir signal_driven --broker kafka` | escolhe o broker do Signal Stream: `nats` (padrão), `kafka` ou `rabbit-stream` |
| `python cinema.py status` | o que está no ar, com as portas |
| `python cinema.py logs <arquitetura> [serviço]` | logs do laboratório, ou de um serviço (`kafka`, `nats`, `postgres`...) |
| `python cinema.py testar <arquitetura>` | roda de novo a verificação dos exemplos e os testes da arquitetura |
| `python cinema.py shell <arquitetura>` | um terminal dentro do laboratório, já com tudo instalado |
| `python cinema.py descer [<arquitetura>]` | para tudo (`--limpar` apaga também os dados; `--todas`) |
| `python cinema.py docs` | regera a documentação das APIs em `docs/api` |
| `python cinema.py portal` | sobe só o portal de docs |
| `python cinema.py doutor` | confere o Docker, o Compose, as portas e as chaves de API |

Uma arquitetura por vez: as portas são as mesmas, então `subir` para a que estiver no ar antes de subir a nova.
Cada arquitetura é um projeto do Compose (`cinema-event-driven`, por exemplo), com a sua própria rede e os seus volumes.

Ao subir, o laboratório:

1. espera a infraestrutura da arquitetura responder;
2. gera os stubs gRPC a partir dos `.proto` (em `.gerado/`);
3. confere os exemplos da arquitetura (`python verificar.py <arquitetura>`) e roda os testes dela;
4. sobe a aplicação em `:8000` (ou a página do laboratório) e fica no ar para o `cinema shell`.

O código é montado no contêiner: o que você edita no seu computador vale na hora lá dentro.

### Direto pelo Docker Compose

A CLI só monta os comandos do Compose, e mostra cada um antes de rodar. Para fazer à mão:

```
ARQUITETURA=event_driven docker compose -p cinema-event-driven --profile event-driven up -d --build
```

`compose.yaml` (na raiz) inclui `infra/compose.yaml` e acrescenta o `laboratorio` e o `docs`.

## O que cada arquitetura sobe

| Arquitetura | `subir` | Infraestrutura | No laboratório | Testes ao subir |
|---|---|---|---|---|
| Monolithic | `monolithic` | — (em memória) | **a API de compras roda** em :8000 | núcleo |
| Microservice | `microservice` | PostgreSQL, MongoDB, Redis | docs + infra + testes | núcleo |
| Micro Frontends | `micro_frontends` | — | docs + testes (o React roda com Node) | núcleo |
| Request-Driven | `request_driven` | PostgreSQL | docs + infra + testes + stubs gRPC | núcleo |
| Event-Driven | `event_driven` | PostgreSQL, MongoDB, Kafka, EventStoreDB, RabbitMQ | docs + infra + testes | núcleo |
| Command-Driven | `command_driven` | PostgreSQL, EventStoreDB, RabbitMQ | docs + infra + testes | núcleo |
| Message-Driven | `message_driven` | PostgreSQL, MongoDB, Kafka, Schema Registry | docs + infra + testes | núcleo |
| Signal-Driven | `signal_driven` | **NATS JetStream**, Kafka, RabbitMQ, MongoDB | docs + infra + testes + **exemplo NATS** | núcleo, sinais, NATS JetStream |
| Cellular | `cellular` | PostgreSQL (pgvector), MongoDB, Kafka, EventStoreDB, NATS | docs + infra + testes | núcleo, inteligência |
| Agentic | `agentic` | PostgreSQL (pgvector) | docs + infra + testes | mensageria dos agentes |
| Streaming | `streaming` | Mosquitto (MQTT) | docs + infra + stubs gRPC | núcleo |
| Legacy Modernization | `legacy_modernization` | — | docs + testes | bilheteria |

**Situação:** hoje o Monolithic roda inteiro como serviço. Nas outras arquiteturas, o laboratório sobe a
infraestrutura, confere os exemplos, roda os testes e documenta as APIs. As aplicações passam a rodar como
serviços arquitetura por arquitetura: cada uma ganha um módulo em `laboratorio/apps/<arquitetura>.py` e o campo
`aplicacao` em `laboratorio/arquiteturas.json`.

### Portas no seu computador

| Serviço | Endereço |
|---|---|
| Aplicação / laboratório | http://localhost:8000 |
| Portal de docs | http://localhost:8080 |
| PostgreSQL | localhost:5432 (usuário, senha e banco: `cinema`) |
| MongoDB | localhost:27017 |
| Redis | localhost:6379 |
| Kafka | localhost:19092 (dentro dos contêineres: `kafka:9092`) |
| Schema Registry | http://localhost:8081 |
| EventStoreDB | http://localhost:2113 |
| RabbitMQ | localhost:5672 · Streams 5552 · painel http://localhost:15672 (guest/guest) |
| NATS JetStream | localhost:4222 · monitoramento http://localhost:8222 |
| Mosquitto (MQTT) | localhost:1883 |

Os nomes usados pelo código dos exemplos (`eventstore`, `db-gestao-filmes`, `conhecimento-db`, `nats`...) são
apelidos de rede no compose: o mesmo código roda no laboratório sem mudar endereços.

## Testar

### Monolithic: o fluxo da compra, de ponta a ponta

```
python cinema.py subir monolithic
curl localhost:8000/_dados                              # o filme e as sessões criados ao subir, com os IDs
curl -X POST localhost:8000/compras -H 'Content-Type: application/json' \
     -d '{"clienteId": "cliente-1", "sessaoId": "<id da sessão>"}'
curl -X POST localhost:8000/compras/<id da compra>/assentos -d '{"assentos": ["F7", "F8"]}'
curl localhost:8000/compras/<id da compra>
```

Recusas de negócio voltam como `422` com `code` e `message` (por exemplo, `SESSAO_NAO_ENCONTRADA`). O mesmo dá para
fazer pelo portal: em http://localhost:8080/#monolithic, o **Try it out** do Swagger UI chama a API de verdade.

### Signal-Driven com NATS JetStream

```
python cinema.py subir signal_driven            # o Signal Stream usa o NATS por padrão
python cinema.py logs signal_driven             # o exemplo NATS roda junto com os testes
python cinema.py testar signal_driven           # ou roda de novo, quando quiser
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

| Teste | O que cobre |
|---|---|
| `nosso_cinema/testes/test_nucleo.py` | o fluxo da compra conduzido pela orquestração, com compensações, em memória |
| `signal_driven/testes/test_signals.py` | os sinais do capítulo (evento, comando, resultado, erro, falha, pergunta, resposta, alerta) |
| `signal_driven/nats_jetstream/exemplo.py` | os sinais no NATS JetStream: prioridade, ack/nak e deduplicação |
| `cellular/testes/test_inteligencia.py` | as células de inteligência |
| `agentic/testes/test_mensageria.py` | a mensageria entre agentes |
| `legacy_modernization/bilheteria/testes.py` | a bilheteria na modernização (LeMoM) |

## Documentação das APIs

Cada aplicação tem o seu contrato documentado e gerado do próprio código, para mostrar o caminho de cada teste:

- **OpenAPI 3.1**: as rotas HTTP dos BFFs e serviços (`@app.get`, `@app.post`...), com os parâmetros, os campos do
  corpo, os códigos de resposta e o arquivo e a linha de cada rota;
- **AsyncAPI 3.0**: os canais de cada aplicação (`<contexto>.outbound`, `.inbound`, `.dls`), quem publica e quem
  consome, com o envelope CloudEvents e o schema de cada evento de domínio; em Signal-Driven e Cellular, os sinais
  que cada célula emite e recebe, como declarados para o Signal Registry;
- **gRPC**: os serviços, RPCs e mensagens de cada `.proto`.

Para navegar: http://localhost:8080 (sobe junto com a arquitetura, ou só ele com `python cinema.py portal`).
Para ler no GitHub: [docs/api](docs/api/README.md). Depois de mudar o código, regere com `python cinema.py docs`
e recarregue o portal. O gerador é `laboratorio/gerar_docs.py`, e os documentos passam na validação dos schemas
oficiais do OpenAPI e da AsyncAPI.

## Estrutura

```
exemplos/
├── cinema.py               a CLI do laboratório
├── compose.yaml            o laboratório e o portal; inclui infra/compose.yaml
├── infra/compose.yaml      infraestrutura de referência, por perfil (uma por arquitetura)
├── laboratorio/            a imagem, a entrada do contêiner, o servidor HTTP, as aplicações que já rodam,
│                           o manifesto das arquiteturas e o gerador das docs
├── docs/                   o portal (index.html) e as docs geradas (api/)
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
`SIGNAL_REGISTRY` para ele (o laboratório repassa a variável: `SIGNAL_REGISTRY=http://... python cinema.py subir signal_driven`).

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
python -m laboratorio.servidor laboratorio.apps.monolithic   # o monólito em http://localhost:8000
```
