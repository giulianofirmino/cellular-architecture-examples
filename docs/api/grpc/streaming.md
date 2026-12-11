# gRPC · `streaming/proto/streaming.proto`

Pacote: `nosso_cinema.streaming`. Gerado por `laboratorio/gerar_docs.py`.

Para chamar um serviço que está no ar, use o grpcurl ou o Postman, com este .proto. No laboratório, os stubs Python ficam em `.gerado/` (nosso_cinema_pb2, streaming_pb2...).

## Serviço Sessoes



| RPC | Entrada | Saída | Descrição |
|---|---|---|---|
| `BuscarSessao` | `SessaoId` | `Sessao` | Unary: uma pergunta, uma resposta |
| `AcompanharOcupacao` | `SessaoId` | `stream Ocupacao` | Server Streaming |
| `EnviarLeituras` | `stream LeituraCatraca` | `Resumo` | Client Streaming |
| `EscolherAssentos` | `stream Escolha` | `stream MapaAssentos` | Bidirectional Streaming |

## Mensagens

### SessaoId



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### Sessao



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### Ocupacao



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### LeituraCatraca



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### Resumo



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### Escolha



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### MapaAssentos



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|
