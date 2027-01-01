# API documentation

Generated from the code by `python cinema.py docs` (`lab/generate_docs.py`). To browse with Swagger UI and AsyncAPI, start the portal: `python cinema.py portal` and open http://localhost:8080.

## Monolithic

| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |
|---|---|---|
| Monolith · :8101 (runs) | [4 routes](monolithic/monolith.openapi.json) |  |

## Microservice

| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |
|---|---|---|
| Ticket purchase · :8101 | [2 routes](microservice/ticket-purchase.openapi.json) |  |
| Movie management · :8102 | [2 routes](microservice/movie-management.openapi.json) |  |
| Scale · example | [1 routes](microservice/scale.openapi.json) |  |
| Transactions · example | [10 routes](microservice/transactions.openapi.json) |  |

## Micro Frontends

| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |
|---|---|---|
| Shell · :8101 | [1 routes](micro_frontends/shell.openapi.json) |  |

## Request-Driven

| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |
|---|---|---|
| BFF · :8101 | [8 routes](request_driven/bff.openapi.json) |  |
| App BFF · :8102 | [1 routes](request_driven/app-bff.openapi.json) |  |
| Orchestration control · :8103 | [3 routes](request_driven/orchestration-control.openapi.json) |  |
| Ticket purchase · :8104 | [4 routes](request_driven/ticket-purchase.openapi.json) |  |
| Shopping cart · :8105 | [3 routes](request_driven/shopping-cart.openapi.json) |  |
| Ticket issuance · :8106 |  |  |
| Movie management · :8107 |  |  |
| My tickets VAS · :8108 | [1 routes](request_driven/my-tickets-vas.openapi.json) |  |
| Showtime VAS · :8109 | [1 routes](request_driven/showtime-vas.openapi.json) |  |
| Antipatterns · example |  |  |
| Communication · example | [5 routes](request_driven/communication.openapi.json) | [Communication](request_driven/communication.asyncapi.json) |
| Preparation · example | [1 routes](request_driven/preparation.openapi.json) | [Preparation](request_driven/preparation.asyncapi.json) |
| Queries · example | [3 routes](request_driven/queries.openapi.json) |  |
| Rest gRPC · example | [1 routes](request_driven/rest_grpc.openapi.json) |  |

## Event-Driven

| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |
|---|---|---|
| BFF · :8101 | [2 routes](event_driven/bff.openapi.json) | [BFF](event_driven/bff.asyncapi.json) |
| Ticket purchase · :8102 |  | [Ticket purchase](event_driven/ticket-purchase.asyncapi.json) |
| Ticket issuance · :8103 |  | [Ticket issuance](event_driven/ticket-issuance.asyncapi.json) |
| My tickets VAS · :8104 | [1 routes](event_driven/my-tickets-vas.openapi.json) | [My tickets VAS](event_driven/my-tickets-vas.asyncapi.json) |
| Showtime occupancy · :8105 |  | [Showtime occupancy](event_driven/showtime-occupancy.asyncapi.json) |
| Purchase composer · :8106 |  | [Purchase composer](event_driven/purchase-composer.asyncapi.json) |
| Merge showcase · :8107 |  | [Merge showcase](event_driven/merge-showcase.asyncapi.json) |
| Notification · :8108 |  | [Notification](event_driven/notification.asyncapi.json) |
| Analytics · :8109 |  | [Analytics](event_driven/analytics.asyncapi.json) |
| Ticket issuance subscriber · :8110 |  | [Ticket issuance subscriber](event_driven/ticket-issuance-subscriber.asyncapi.json) |
| Re executor issuance · :8111 |  | [Re executor issuance](event_driven/re-executor-issuance.asyncapi.json) |
| Ticket sink · :8112 |  | [Ticket sink](event_driven/ticket-sink.asyncapi.json) |
| Service agent · :8113 | [1 routes](event_driven/service-agent.openapi.json) | [Service agent](event_driven/service-agent.asyncapi.json) |
| Exchange agent · :8114 |  | [Exchange agent](event_driven/exchange-agent.asyncapi.json) |
| A2A server · :8115 |  | [A2A server](event_driven/a2a-server.asyncapi.json) |
| MCP server · :8116 | [1 routes](event_driven/mcp-server.openapi.json) | [MCP server](event_driven/mcp-server.asyncapi.json) |
| Antipatterns · example |  | [Antipatterns](event_driven/antipatterns.asyncapi.json) |

## Command-Driven

| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |
|---|---|---|
| Checkout BFF · :8101 | [2 routes](command_driven/checkout-bff.openapi.json) | [Checkout BFF](command_driven/checkout-bff.asyncapi.json) |
| Ticket purchase · :8102 |  | [Ticket purchase](command_driven/ticket-purchase.asyncapi.json) |
| Shopping cart · :8103 |  | [Shopping cart](command_driven/shopping-cart.asyncapi.json) |
| My tickets VAS · :8104 | [5 routes](command_driven/my-tickets-vas.openapi.json) | [My tickets VAS](command_driven/my-tickets-vas.asyncapi.json) |
| Command router · :8105 |  | [Command router](command_driven/command-router.asyncapi.json) |
| Payment subscriber · :8106 |  | [Payment subscriber](command_driven/payment-subscriber.asyncapi.json) |
| Re executor payments · :8107 |  | [Re executor payments](command_driven/re-executor-payments.asyncapi.json) |
| Service agent · :8108 |  | [Service agent](command_driven/service-agent.asyncapi.json) |
| A2A server · :8109 | [1 routes](command_driven/a2a-server.openapi.json) | [A2A server](command_driven/a2a-server.asyncapi.json) |
| MCP server · :8110 | [1 routes](command_driven/mcp-server.openapi.json) | [MCP server](command_driven/mcp-server.asyncapi.json) |

## Message-Driven

| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |
|---|---|---|
| Ticket purchase · :8101 |  | [Ticket purchase](message_driven/ticket-purchase.asyncapi.json) |
| Ticket issuance · :8102 |  | [Ticket issuance](message_driven/ticket-issuance.asyncapi.json) |
| Purchase router · :8103 |  | [Purchase router](message_driven/purchase-router.asyncapi.json) |
| Item splitter · :8104 |  | [Item splitter](message_driven/item-splitter.asyncapi.json) |
| Purchase enricher · :8105 |  | [Purchase enricher](message_driven/purchase-enricher.asyncapi.json) |
| Approved purchases filter · :8106 |  | [Approved purchases filter](message_driven/approved-purchases-filter.asyncapi.json) |
| Charge translator · :8107 |  | [Charge translator](message_driven/charge-translator.asyncapi.json) |
| Launch crew · :8108 |  | [Launch crew](message_driven/launch-crew.asyncapi.json) |
| Service agent · :8109 |  | [Service agent](message_driven/service-agent.asyncapi.json) |
| A2A server · :8110 |  | [A2A server](message_driven/a2a-server.asyncapi.json) |
| MCP server · :8111 |  | [MCP server](message_driven/mcp-server.asyncapi.json) |
| Topology · example |  | [Topology](message_driven/topology.asyncapi.json) |

## Signal-Driven

| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |
|---|---|---|
| Ticket purchase · :8101 |  | [ticket-purchase](signal_driven/ticket-purchase.ticket-purchase.asyncapi.json) |
| Shopping cart · :8102 |  | [shopping-cart](signal_driven/shopping-cart.shopping-cart.asyncapi.json) |
| Ticket issuance · :8103 |  | [ticket-issuance](signal_driven/ticket-issuance.ticket-issuance.asyncapi.json) |
| Movie management · :8104 |  | [movie-management](signal_driven/movie-management.movie-management.asyncapi.json) |
| My tickets VAS · :8105 |  | [purchase-query](signal_driven/my-tickets-vas.purchase-query.asyncapi.json) |
| My tickets MFE · :8106 |  | [my-tickets](signal_driven/my-tickets-mfe.my-tickets.asyncapi.json) |
| Showtime occupancy VAS · :8107 |  | [showtime-occupancy](signal_driven/showtime-occupancy-vas.showtime-occupancy.asyncapi.json) |
| Fraud detection INF · :8108 |  | [fraud-detection](signal_driven/fraud-detection-inf.fraud-detection.asyncapi.json) |
| Customer service AGT · :8109 |  | [customer-service](signal_driven/customer-service-agt.customer-service.asyncapi.json) |
| Movie recommendation AGT · :8110 |  | [movie-recommendation](signal_driven/movie-recommendation-agt.movie-recommendation.asyncapi.json) |
| A2A server · :8111 |  | [a2a-public](signal_driven/a2a-server.a2a-public.asyncapi.json) |
| MCP server · :8112 |  | [mcp-public](signal_driven/mcp-server.mcp-public.asyncapi.json) |
| Nats jetstream · example |  | [Nats jetstream](signal_driven/nats_jetstream.asyncapi.json) |

## Cellular

| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |
|---|---|---|
| Presentation cell · :8101 | [4 routes](cellular/presentation-cell.openapi.json) | [Presentation cell](cellular/presentation-cell.asyncapi.json) |
| Facade cell · :8102 | [2 routes](cellular/facade-cell.openapi.json) | [Facade cell](cellular/facade-cell.asyncapi.json) |
| Orchestration cell · :8103 | [1 routes](cellular/orchestration-cell.openapi.json) | [Orchestration cell](cellular/orchestration-cell.asyncapi.json) |
| Processing cell · :8104 | [3 routes](cellular/processing-cell.openapi.json) | [Processing cell](cellular/processing-cell.asyncapi.json) |
| Abstraction cell · :8105 | [3 routes](cellular/abstraction-cell.openapi.json) | [Abstraction cell](cellular/abstraction-cell.asyncapi.json) |
| Query cell · :8106 | [4 routes](cellular/query-cell.openapi.json) | [Query cell](cellular/query-cell.asyncapi.json) |
| Ui notification cell · :8107 | [2 routes](cellular/ui-notification-cell.openapi.json) | [Ui notification cell](cellular/ui-notification-cell.asyncapi.json) |
| Partner notification cell · :8108 | [2 routes](cellular/partner-notification-cell.openapi.json) | [Partner notification cell](cellular/partner-notification-cell.asyncapi.json) |
| Generative cell · :8109 | [2 routes](cellular/generative-cell.openapi.json) | [Generative cell](cellular/generative-cell.asyncapi.json) |
| Inference cell · :8110 | [2 routes](cellular/inference-cell.openapi.json) | [Inference cell](cellular/inference-cell.asyncapi.json) |
| Knowledge cell · :8111 | [2 routes](cellular/knowledge-cell.openapi.json) | [Knowledge cell](cellular/knowledge-cell.asyncapi.json) |
| Information cell · :8112 |  | [Information cell](cellular/information-cell.asyncapi.json) |
| Amount cell · example | [2 routes](cellular/amount_cell.openapi.json) | [Amount cell](cellular/amount_cell.asyncapi.json) |
| Interactions · example | [1 routes](cellular/interactions.openapi.json) | [Interactions](cellular/interactions.asyncapi.json) |

## Agentic

| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |
|---|---|---|
| Single · :8101 |  | [Single](agentic/single.asyncapi.json) |
| Multi · :8102 | [6 routes](agentic/multi.openapi.json) |  |
| Protocols · :8103 | [2 routes](agentic/protocols.openapi.json) |  |
| Adaptation · example | [2 routes](agentic/adaptation.openapi.json) | [Adaptation](agentic/adaptation.asyncapi.json) |
| Knowledge · example | [1 routes](agentic/knowledge.openapi.json) | [Knowledge](agentic/knowledge.asyncapi.json) |
| Patterns · example |  |  |
| Workflows · example |  |  |

## Streaming

| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |
|---|---|---|
| Streaming · :8101 | [2 routes](streaming/streaming.openapi.json) |  |

## Legacy Modernization

| Service or example | HTTP (OpenAPI) | Messages (AsyncAPI) |
|---|---|---|
| Box office · :8101 | [7 routes](legacy_modernization/box_office.openapi.json) |  |

## gRPC

- [request_driven/proto/our_cinema.proto](grpc/our_cinema.md): MovieManagement, Purchases, Cart, Issuance, Showtimes
- [streaming/proto/streaming.proto](grpc/streaming.md): Showtimes
