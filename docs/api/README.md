# Documentação das APIs

Gerada do código por `python cinema.py docs` (`laboratorio/gerar_docs.py`). Para navegar com o Swagger UI e o AsyncAPI, suba o portal: `python cinema.py portal` e abra http://localhost:8080.

## Monolithic

| Aplicação | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Compra ingressos (roda no laboratório) | [4 rotas](monolithic/compra_ingressos.openapi.json) |  |

## Microservice

| Aplicação | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Gestao filmes | [2 rotas](microservice/gestao_filmes.openapi.json) |  |
| Transacoes | [10 rotas](microservice/transacoes.openapi.json) |  |

## Micro Frontends

| Aplicação | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Shell | [1 rotas](micro_frontends/shell.openapi.json) |  |

## Request-Driven

| Aplicação | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| App BFF | [1 rotas](request_driven/app_bff.openapi.json) |  |
| BFF | [8 rotas](request_driven/bff.openapi.json) |  |
| Carrinho compras | [3 rotas](request_driven/carrinho_compras.openapi.json) |  |
| Compra ingressos | [4 rotas](request_driven/compra_ingressos.openapi.json) |  |
| Comunicacao | [5 rotas](request_driven/comunicacao.openapi.json) | [Comunicacao](request_driven/comunicacao.asyncapi.json) |
| Consultas | [3 rotas](request_driven/consultas.openapi.json) |  |
| Meus ingressos VAS | [1 rotas](request_driven/meus_ingressos_vas.openapi.json) |  |
| Orchestration control | [3 rotas](request_driven/orchestration_control.openapi.json) |  |
| Preparacao | [1 rotas](request_driven/preparacao.openapi.json) | [Preparacao](request_driven/preparacao.asyncapi.json) |
| Rest gRPC | [1 rotas](request_driven/rest_grpc.openapi.json) |  |
| Sessao VAS | [1 rotas](request_driven/sessao_vas.openapi.json) |  |

## Event-Driven

| Aplicação | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Agente atendimento | [1 rotas](event_driven/agente_atendimento.openapi.json) | [Agente atendimento](event_driven/agente_atendimento.asyncapi.json) |
| Agente trocas |  | [Agente trocas](event_driven/agente_trocas.asyncapi.json) |
| Analytics |  | [Analytics](event_driven/analytics.asyncapi.json) |
| Antipadroes |  | [Antipadroes](event_driven/antipadroes.asyncapi.json) |
| BFF | [2 rotas](event_driven/bff.openapi.json) | [BFF](event_driven/bff.asyncapi.json) |
| Compositor compras |  | [Compositor compras](event_driven/compositor_compras.asyncapi.json) |
| Compra ingressos |  | [Compra ingressos](event_driven/compra_ingressos.asyncapi.json) |
| Emissao ingressos |  | [Emissao ingressos](event_driven/emissao_ingressos.asyncapi.json) |
| Meus ingressos VAS | [1 rotas](event_driven/meus_ingressos_vas.openapi.json) | [Meus ingressos VAS](event_driven/meus_ingressos_vas.asyncapi.json) |
| Notificacao |  | [Notificacao](event_driven/notificacao.asyncapi.json) |
| Ocupacao sessoes |  | [Ocupacao sessoes](event_driven/ocupacao_sessoes.asyncapi.json) |
| Re executor emissao |  | [Re executor emissao](event_driven/re_executor_emissao.asyncapi.json) |
| Servidor A2A |  | [Servidor A2A](event_driven/servidor_a2a.asyncapi.json) |
| Servidor MCP | [1 rotas](event_driven/servidor_mcp.openapi.json) | [Servidor MCP](event_driven/servidor_mcp.asyncapi.json) |
| Sink de ingressos |  | [Sink de ingressos](event_driven/sink_de_ingressos.asyncapi.json) |
| Subscriber emissao ingressos |  | [Subscriber emissao ingressos](event_driven/subscriber_emissao_ingressos.asyncapi.json) |

## Command-Driven

| Aplicação | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Agente atendimento |  | [Agente atendimento](command_driven/agente_atendimento.asyncapi.json) |
| Carrinho compras |  | [Carrinho compras](command_driven/carrinho_compras.asyncapi.json) |
| Checkout BFF | [2 rotas](command_driven/checkout_bff.openapi.json) | [Checkout BFF](command_driven/checkout_bff.asyncapi.json) |
| Compra ingressos |  | [Compra ingressos](command_driven/compra_ingressos.asyncapi.json) |
| Meus ingressos VAS | [5 rotas](command_driven/meus_ingressos_vas.openapi.json) | [Meus ingressos VAS](command_driven/meus_ingressos_vas.asyncapi.json) |
| Re executor pagamentos |  | [Re executor pagamentos](command_driven/re_executor_pagamentos.asyncapi.json) |
| Roteador comandos |  | [Roteador comandos](command_driven/roteador_comandos.asyncapi.json) |
| Servidor A2A | [1 rotas](command_driven/servidor_a2a.openapi.json) | [Servidor A2A](command_driven/servidor_a2a.asyncapi.json) |
| Servidor MCP | [1 rotas](command_driven/servidor_mcp.openapi.json) | [Servidor MCP](command_driven/servidor_mcp.asyncapi.json) |
| Subscriber pagamentos |  | [Subscriber pagamentos](command_driven/subscriber_pagamentos.asyncapi.json) |

## Message-Driven

| Aplicação | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Agente atendimento |  | [Agente atendimento](message_driven/agente_atendimento.asyncapi.json) |
| Compra ingressos |  | [Compra ingressos](message_driven/compra_ingressos.asyncapi.json) |
| Crew lancamento |  | [Crew lancamento](message_driven/crew_lancamento.asyncapi.json) |
| Emissao ingressos |  | [Emissao ingressos](message_driven/emissao_ingressos.asyncapi.json) |
| Router compras |  | [Router compras](message_driven/router_compras.asyncapi.json) |
| Servidor A2A |  | [Servidor A2A](message_driven/servidor_a2a.asyncapi.json) |
| Servidor MCP |  | [Servidor MCP](message_driven/servidor_mcp.asyncapi.json) |
| Topologia |  | [Topologia](message_driven/topologia.asyncapi.json) |

## Signal-Driven

| Aplicação | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Atendimento cliente AGT |  | [atendimento-cliente](signal_driven/atendimento_cliente_agt.atendimento-cliente.asyncapi.json) |
| Carrinho compras |  | [carrinho-compras](signal_driven/carrinho_compras.carrinho-compras.asyncapi.json) |
| Compra ingressos |  | [compra-ingressos](signal_driven/compra_ingressos.compra-ingressos.asyncapi.json) |
| Emissao ingressos |  | [emissao-ingressos](signal_driven/emissao_ingressos.emissao-ingressos.asyncapi.json) |
| Gestao filmes |  | [gestao-filmes](signal_driven/gestao_filmes.gestao-filmes.asyncapi.json) |
| Meus ingressos VAS |  | [consulta-compras](signal_driven/meus_ingressos_vas.consulta-compras.asyncapi.json) |
| Nats jetstream |  | [Nats jetstream](signal_driven/nats_jetstream.asyncapi.json) |
| Ocupacao sessoes VAS |  | [ocupacao-sessoes](signal_driven/ocupacao_sessoes_vas.ocupacao-sessoes.asyncapi.json) |
| Servidor A2A |  | [a2a-publico](signal_driven/servidor_a2a.a2a-publico.asyncapi.json) |
| Servidor MCP |  | [mcp-publico](signal_driven/servidor_mcp.mcp-publico.asyncapi.json) |

## Cellular

| Aplicação | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Celula de abstracao | [3 rotas](cellular/celula_de_abstracao.openapi.json) | [Celula de abstracao](cellular/celula_de_abstracao.asyncapi.json) |
| Celula de apresentacao | [4 rotas](cellular/celula_de_apresentacao.openapi.json) | [Celula de apresentacao](cellular/celula_de_apresentacao.asyncapi.json) |
| Celula de consulta | [4 rotas](cellular/celula_de_consulta.openapi.json) | [Celula de consulta](cellular/celula_de_consulta.asyncapi.json) |
| Celula de fachada | [2 rotas](cellular/celula_de_fachada.openapi.json) | [Celula de fachada](cellular/celula_de_fachada.asyncapi.json) |
| Celula de notificacao parceiros | [2 rotas](cellular/celula_de_notificacao_parceiros.openapi.json) | [Celula de notificacao parceiros](cellular/celula_de_notificacao_parceiros.asyncapi.json) |
| Celula de notificacao ui | [2 rotas](cellular/celula_de_notificacao_ui.openapi.json) | [Celula de notificacao ui](cellular/celula_de_notificacao_ui.asyncapi.json) |
| Celula de orquestracao | [1 rotas](cellular/celula_de_orquestracao.openapi.json) | [Celula de orquestracao](cellular/celula_de_orquestracao.asyncapi.json) |
| Celula de processamento | [3 rotas](cellular/celula_de_processamento.openapi.json) | [Celula de processamento](cellular/celula_de_processamento.asyncapi.json) |
| Generative cell | [2 rotas](cellular/generative_cell.openapi.json) | [Generative cell](cellular/generative_cell.asyncapi.json) |
| Inference cell | [2 rotas](cellular/inference_cell.openapi.json) | [Inference cell](cellular/inference_cell.asyncapi.json) |
| Information cell |  | [Information cell](cellular/information_cell.asyncapi.json) |
| Interacoes | [1 rotas](cellular/interacoes.openapi.json) | [Interacoes](cellular/interacoes.asyncapi.json) |
| Knowledge cell | [2 rotas](cellular/knowledge_cell.openapi.json) | [Knowledge cell](cellular/knowledge_cell.asyncapi.json) |

## Agentic

| Aplicação | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Adaptacao | [2 rotas](agentic/adaptacao.openapi.json) | [Adaptacao](agentic/adaptacao.asyncapi.json) |
| Conhecimento | [1 rotas](agentic/conhecimento.openapi.json) | [Conhecimento](agentic/conhecimento.asyncapi.json) |
| Multi | [6 rotas](agentic/multi.openapi.json) |  |
| Protocolos | [2 rotas](agentic/protocolos.openapi.json) |  |
| Single |  | [Single](agentic/single.asyncapi.json) |

## Streaming

| Aplicação | HTTP (OpenAPI) | Mensagens (AsyncAPI) |
|---|---|---|
| Polling | [1 rotas](streaming/polling.openapi.json) |  |
| SSE | [1 rotas](streaming/sse.openapi.json) |  |

## gRPC

- [request_driven/proto/nosso_cinema.proto](grpc/nosso_cinema.md): GestaoFilmes, Compras, Carrinho, Emissao, Sessoes
- [streaming/proto/streaming.proto](grpc/streaming.md): Sessoes
