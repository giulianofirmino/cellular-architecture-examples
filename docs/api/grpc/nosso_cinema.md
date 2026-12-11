# gRPC · `request_driven/proto/nosso_cinema.proto`

Pacote: `nosso_cinema`. Gerado por `laboratorio/gerar_docs.py`.

Para chamar um serviço que está no ar, use o grpcurl ou o Postman, com este .proto. No laboratório, os stubs Python ficam em `.gerado/` (nosso_cinema_pb2, streaming_pb2...).

## Serviço GestaoFilmes



| RPC | Entrada | Saída | Descrição |
|---|---|---|---|
| `ListarSessoes` | `ListarSessoesRequest` | `ListarSessoesReply` |  |

## Serviço Compras



| RPC | Entrada | Saída | Descrição |
|---|---|---|---|
| `Criar` | `CriarCompraRequest` | `CompraReply` |  |

## Serviço Carrinho



| RPC | Entrada | Saída | Descrição |
|---|---|---|---|
| `AprovarPagamento` | `AprovarPagamentoRequest` | `PagamentoReply` |  |

## Serviço Emissao



| RPC | Entrada | Saída | Descrição |
|---|---|---|---|
| `EmitirIngressos` | `EmitirIngressosRequest` | `EmitirIngressosReply` |  |

## Serviço Sessoes



| RPC | Entrada | Saída | Descrição |
|---|---|---|---|
| `Buscar` | `BuscarSessaoRequest` | `Sessao` |  |

## Mensagens

### ListarSessoesRequest



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### Sessao



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### ListarSessoesReply



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### CriarCompraRequest



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### CompraReply



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### AprovarPagamentoRequest



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### PagamentoReply



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### EmitirIngressosRequest



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### EmitirIngressosReply



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|

### BuscarSessaoRequest



| Campo | Tipo | Nº | Descrição |
|---|---|---|---|
