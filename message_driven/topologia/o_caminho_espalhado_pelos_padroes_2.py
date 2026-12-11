"""O caminho espalhado pelos padrões: trecho do livro, ilustrativo."""
# contexto: uuid4
# [livro]
def traduzir(compra: dict) -> dict:
    return {"kind": "command", "type": "EmitirIngressos", "id": str(uuid4()),
            "correlationid": compra["correlationid"],          # a mesma jornada
            "key": compra["key"], "data": {"compraId": compra["data"]["compraId"]}}
# [/livro]
