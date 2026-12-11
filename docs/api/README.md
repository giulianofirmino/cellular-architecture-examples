# Documentação das APIs

Gerada do código por `python cinema.py docs` (`laboratorio/gerar_docs.py`). Para navegar com o Swagger UI e o AsyncAPI, suba o portal: `python cinema.py portal` e abra http://localhost:8080.

## Monolithic

| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Monólito · :8101 (roda) | [4 rotas](monolithic/monolito.openapi.json) |  |

## Microservice

| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Compra ingressos · :8101 |  |  |
| Gestão filmes · :8102 | [2 rotas](microservice/gestao-filmes.openapi.json) |  |
| Transações · exemplo | [10 rotas](microservice/transacoes.openapi.json) |  |

## Micro Frontends

| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Shell · :8101 | [1 rotas](micro_frontends/shell.openapi.json) |  |

## Request-Driven

| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| BFF · :8101 | [8 rotas](request_driven/bff.openapi.json) |  |
| App BFF · :8102 | [1 rotas](request_driven/app-bff.openapi.json) |  |
| Orchestration control · :8103 | [3 rotas](request_driven/orchestration-control.openapi.json) |  |
| Compra ingressos · :8104 | [4 rotas](request_driven/compra-ingressos.openapi.json) |  |
| Carrinho compras · :8105 | [3 rotas](request_driven/carrinho-compras.openapi.json) |  |
| Emissão ingressos · :8106 |  |  |
| Gestão filmes · :8107 |  |  |
| Meus ingressos VAS · :8108 | [1 rotas](request_driven/meus-ingressos-vas.openapi.json) |  |
| Sessão VAS · :8109 | [1 rotas](request_driven/sessao-vas.openapi.json) |  |
| Antipadrões · exemplo |  |  |
| Comunicação · exemplo | [5 rotas](request_driven/comunicacao.openapi.json) | [Comunicação](request_driven/comunicacao.asyncapi.json) |
| Consultas · exemplo | [3 rotas](request_driven/consultas.openapi.json) |  |
| Preparação · exemplo | [1 rotas](request_driven/preparacao.openapi.json) | [Preparação](request_driven/preparacao.asyncapi.json) |
| Rest gRPC · exemplo | [1 rotas](request_driven/rest_grpc.openapi.json) |  |

## Event-Driven

| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| BFF · :8101 | [2 rotas](event_driven/bff.openapi.json) | [BFF](event_driven/bff.asyncapi.json) |
| Compra ingressos · :8102 |  | [Compra ingressos](event_driven/compra-ingressos.asyncapi.json) |
| Emissão ingressos · :8103 |  | [Emissão ingressos](event_driven/emissao-ingressos.asyncapi.json) |
| Meus ingressos VAS · :8104 | [1 rotas](event_driven/meus-ingressos-vas.openapi.json) | [Meus ingressos VAS](event_driven/meus-ingressos-vas.asyncapi.json) |
| Ocupação sessões · :8105 |  | [Ocupação sessões](event_driven/ocupacao-sessoes.asyncapi.json) |
| Compositor compras · :8106 |  | [Compositor compras](event_driven/compositor-compras.asyncapi.json) |
| Merge vitrine · :8107 |  | [Merge vitrine](event_driven/merge-vitrine.asyncapi.json) |
| Notificação · :8108 |  | [Notificação](event_driven/notificacao.asyncapi.json) |
| Analytics · :8109 |  | [Analytics](event_driven/analytics.asyncapi.json) |
| Subscriber emissão ingressos · :8110 |  | [Subscriber emissão ingressos](event_driven/subscriber-emissao-ingressos.asyncapi.json) |
| Re executor emissão · :8111 |  | [Re executor emissão](event_driven/re-executor-emissao.asyncapi.json) |
| Sink de ingressos · :8112 |  | [Sink de ingressos](event_driven/sink-de-ingressos.asyncapi.json) |
| Agente atendimento · :8113 | [1 rotas](event_driven/agente-atendimento.openapi.json) | [Agente atendimento](event_driven/agente-atendimento.asyncapi.json) |
| Agente trocas · :8114 |  | [Agente trocas](event_driven/agente-trocas.asyncapi.json) |
| Servidor A2A · :8115 |  | [Servidor A2A](event_driven/servidor-a2a.asyncapi.json) |
| Servidor MCP · :8116 | [1 rotas](event_driven/servidor-mcp.openapi.json) | [Servidor MCP](event_driven/servidor-mcp.asyncapi.json) |
| Antipadrões · exemplo |  | [Antipadrões](event_driven/antipadroes.asyncapi.json) |

## Command-Driven

| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Checkout BFF · :8101 | [2 rotas](command_driven/checkout-bff.openapi.json) | [Checkout BFF](command_driven/checkout-bff.asyncapi.json) |
| Compra ingressos · :8102 |  | [Compra ingressos](command_driven/compra-ingressos.asyncapi.json) |
| Carrinho compras · :8103 |  | [Carrinho compras](command_driven/carrinho-compras.asyncapi.json) |
| Meus ingressos VAS · :8104 | [5 rotas](command_driven/meus-ingressos-vas.openapi.json) | [Meus ingressos VAS](command_driven/meus-ingressos-vas.asyncapi.json) |
| Roteador comandos · :8105 |  | [Roteador comandos](command_driven/roteador-comandos.asyncapi.json) |
| Subscriber pagamentos · :8106 |  | [Subscriber pagamentos](command_driven/subscriber-pagamentos.asyncapi.json) |
| Re executor pagamentos · :8107 |  | [Re executor pagamentos](command_driven/re-executor-pagamentos.asyncapi.json) |
| Agente atendimento · :8108 |  | [Agente atendimento](command_driven/agente-atendimento.asyncapi.json) |
| Servidor A2A · :8109 | [1 rotas](command_driven/servidor-a2a.openapi.json) | [Servidor A2A](command_driven/servidor-a2a.asyncapi.json) |
| Servidor MCP · :8110 | [1 rotas](command_driven/servidor-mcp.openapi.json) | [Servidor MCP](command_driven/servidor-mcp.asyncapi.json) |

## Message-Driven

| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Compra ingressos · :8101 |  | [Compra ingressos](message_driven/compra-ingressos.asyncapi.json) |
| Emissão ingressos · :8102 |  | [Emissão ingressos](message_driven/emissao-ingressos.asyncapi.json) |
| Router compras · :8103 |  | [Router compras](message_driven/router-compras.asyncapi.json) |
| Splitter itens · :8104 |  | [Splitter itens](message_driven/splitter-itens.asyncapi.json) |
| Enricher compras · :8105 |  | [Enricher compras](message_driven/enricher-compras.asyncapi.json) |
| Filter compras aprovadas · :8106 |  | [Filter compras aprovadas](message_driven/filter-compras-aprovadas.asyncapi.json) |
| Translator cobrança · :8107 |  | [Translator cobrança](message_driven/translator-cobranca.asyncapi.json) |
| Crew lançamento · :8108 |  | [Crew lançamento](message_driven/crew-lancamento.asyncapi.json) |
| Agente atendimento · :8109 |  | [Agente atendimento](message_driven/agente-atendimento.asyncapi.json) |
| Servidor A2A · :8110 |  | [Servidor A2A](message_driven/servidor-a2a.asyncapi.json) |
| Servidor MCP · :8111 |  | [Servidor MCP](message_driven/servidor-mcp.asyncapi.json) |
| Topologia · exemplo |  | [Topologia](message_driven/topologia.asyncapi.json) |

## Signal-Driven

| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Compra ingressos · :8101 |  | [compra-ingressos](signal_driven/compra-ingressos.compra-ingressos.asyncapi.json) |
| Carrinho compras · :8102 |  | [carrinho-compras](signal_driven/carrinho-compras.carrinho-compras.asyncapi.json) |
| Emissão ingressos · :8103 |  | [emissao-ingressos](signal_driven/emissao-ingressos.emissao-ingressos.asyncapi.json) |
| Gestão filmes · :8104 |  | [gestao-filmes](signal_driven/gestao-filmes.gestao-filmes.asyncapi.json) |
| Meus ingressos VAS · :8105 |  | [consulta-compras](signal_driven/meus-ingressos-vas.consulta-compras.asyncapi.json) |
| Meus ingressos MFE · :8106 |  | [meus-ingressos](signal_driven/meus-ingressos-mfe.meus-ingressos.asyncapi.json) |
| Ocupação sessões VAS · :8107 |  | [ocupacao-sessoes](signal_driven/ocupacao-sessoes-vas.ocupacao-sessoes.asyncapi.json) |
| Detecção fraudes INF · :8108 |  | [deteccao-fraudes](signal_driven/deteccao-fraudes-inf.deteccao-fraudes.asyncapi.json) |
| Atendimento cliente AGT · :8109 |  | [atendimento-cliente](signal_driven/atendimento-cliente-agt.atendimento-cliente.asyncapi.json) |
| Recomendação filmes AGT · :8110 |  | [recomendacao-filmes](signal_driven/recomendacao-filmes-agt.recomendacao-filmes.asyncapi.json) |
| Servidor A2A · :8111 |  | [a2a-publico](signal_driven/servidor-a2a.a2a-publico.asyncapi.json) |
| Servidor MCP · :8112 |  | [mcp-publico](signal_driven/servidor-mcp.mcp-publico.asyncapi.json) |
| Nats jetstream · exemplo |  | [Nats jetstream](signal_driven/nats_jetstream.asyncapi.json) |

## Cellular

| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Célula de apresentação · :8101 | [4 rotas](cellular/celula-de-apresentacao.openapi.json) | [Célula de apresentação](cellular/celula-de-apresentacao.asyncapi.json) |
| Célula de fachada · :8102 | [2 rotas](cellular/celula-de-fachada.openapi.json) | [Célula de fachada](cellular/celula-de-fachada.asyncapi.json) |
| Célula de orquestração · :8103 | [1 rotas](cellular/celula-de-orquestracao.openapi.json) | [Célula de orquestração](cellular/celula-de-orquestracao.asyncapi.json) |
| Célula de processamento · :8104 | [3 rotas](cellular/celula-de-processamento.openapi.json) | [Célula de processamento](cellular/celula-de-processamento.asyncapi.json) |
| Célula de abstração · :8105 | [3 rotas](cellular/celula-de-abstracao.openapi.json) | [Célula de abstração](cellular/celula-de-abstracao.asyncapi.json) |
| Célula de consulta · :8106 | [4 rotas](cellular/celula-de-consulta.openapi.json) | [Célula de consulta](cellular/celula-de-consulta.asyncapi.json) |
| Célula de notificação ui · :8107 | [2 rotas](cellular/celula-de-notificacao-ui.openapi.json) | [Célula de notificação ui](cellular/celula-de-notificacao-ui.asyncapi.json) |
| Célula de notificação parceiros · :8108 | [2 rotas](cellular/celula-de-notificacao-parceiros.openapi.json) | [Célula de notificação parceiros](cellular/celula-de-notificacao-parceiros.asyncapi.json) |
| Generative cell · :8109 | [2 rotas](cellular/generative-cell.openapi.json) | [Generative cell](cellular/generative-cell.asyncapi.json) |
| Inference cell · :8110 | [2 rotas](cellular/inference-cell.openapi.json) | [Inference cell](cellular/inference-cell.asyncapi.json) |
| Knowledge cell · :8111 | [2 rotas](cellular/knowledge-cell.openapi.json) | [Knowledge cell](cellular/knowledge-cell.asyncapi.json) |
| Information cell · :8112 |  | [Information cell](cellular/information-cell.asyncapi.json) |
| Interações · exemplo | [1 rotas](cellular/interacoes.openapi.json) | [Interações](cellular/interacoes.asyncapi.json) |

## Agentic

| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Single · :8101 |  | [Single](agentic/single.asyncapi.json) |
| Multi · :8102 | [6 rotas](agentic/multi.openapi.json) |  |
| Protocolos · :8103 | [2 rotas](agentic/protocolos.openapi.json) |  |
| Adaptação · exemplo | [2 rotas](agentic/adaptacao.openapi.json) | [Adaptação](agentic/adaptacao.asyncapi.json) |
| Conhecimento · exemplo | [1 rotas](agentic/conhecimento.openapi.json) | [Conhecimento](agentic/conhecimento.asyncapi.json) |
| Padrões · exemplo |  |  |
| Workflows · exemplo |  |  |

## Streaming

| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Streaming · :8101 | [2 rotas](streaming/streaming.openapi.json) |  |

## Legacy Modernization

| Serviço ou exemplo | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Bilheteria · :8101 | [7 rotas](legacy_modernization/bilheteria.openapi.json) |  |

## gRPC

- [request_driven/proto/nosso_cinema.proto](grpc/nosso_cinema.md): GestaoFilmes, Compras, Carrinho, Emissao, Sessoes
- [streaming/proto/streaming.proto](grpc/streaming.md): Sessoes
