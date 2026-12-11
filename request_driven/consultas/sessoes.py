"""As duas formas de enviar uma consulta, sobre a mesma busca: parâmetros na URL e parâmetros no corpo."""
from __future__ import annotations

from comum.web import app, resposta

# [livro:consulta_validar]
FILTROS = {"filme_id": int, "data": str, "sala": int}     # só estes campos podem ser filtrados
CAMPOS = {"id", "inicio", "sala", "preco", "idioma"}      # e só estes podem voltar
ORDENS = {"inicio", "preco"}
LIMITE_PADRAO, LIMITE_MAXIMO = 20, 100


def validar(filtros: dict, campos: list[str], ordem: str | None, limite) -> dict | None:
    """A mesma validação, venha a consulta da URL ou do corpo; None quando ela é inválida."""
    if set(filtros) - FILTROS.keys() or set(campos) - CAMPOS:
        return None
    if ordem and ordem.lstrip("-") not in ORDENS:            # "-preco" ordena do maior para o menor
        return None
    try:
        filtros = {nome: FILTROS[nome](valor) for nome, valor in filtros.items()}
        limite = min(int(limite or LIMITE_PADRAO), LIMITE_MAXIMO)
    except (TypeError, ValueError):
        return None
    return {"filtros": filtros, "campos": campos or sorted(CAMPOS), "ordem": ordem or "inicio", "limite": limite}


def para_sql(consulta: dict) -> tuple[str, dict]:
    """Os nomes vêm das listas acima, e os valores vão como parâmetros: nada do cliente entra no SQL."""
    onde = " AND ".join(f"{nome} = %({nome})s" for nome in consulta["filtros"]) or "TRUE"
    ordem = consulta["ordem"].lstrip("-") + (" DESC" if consulta["ordem"].startswith("-") else "")
    sql = (f"SELECT {', '.join(consulta['campos'])} FROM sessoes WHERE {onde} "
           f"ORDER BY {ordem} LIMIT {consulta['limite']}")
    return sql, consulta["filtros"]
# [/livro:consulta_validar]


def rotas(banco):
    async def responder(consulta: dict | None, invalida: int):
        if consulta is None:
            return resposta(invalida)
        sql, parametros = para_sql(consulta)
        return resposta(200, await banco.buscar(sql, parametros),
                        {"Content-Type": "application/json", "Cache-Control": "public, max-age=60",
                         "Accept-Query": "application/json"})          # anuncia o QUERY e o formato aceito

    # [livro:consulta_url]
    @app.get("/v1/sessoes")        # GET /v1/sessoes?filme_id=42&data=2026-06-20&campos=inicio,sala&ordem=inicio&limite=20
    async def consultar_pela_url(req):
        controle = {"campos", "ordem", "limite"}
        filtros = {nome: valor for nome, valor in req.query.items() if nome not in controle}
        campos = [c for c in req.query.get("campos", "").split(",") if c]
        return await responder(validar(filtros, campos, req.query.get("ordem"), req.query.get("limite")), 400)
    # [/livro:consulta_url]

    # [livro:consulta_corpo]
    @app.query("/v1/sessoes")      # QUERY /v1/sessoes, com a consulta em JSON no corpo
    async def consultar_pelo_corpo(req):
        if req.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return resposta(415, headers={"Accept": "application/json"})   # diz quais formatos aceita
        corpo = req.json() or {}
        consulta = validar(corpo.get("filtros", {}), corpo.get("campos", []), corpo.get("ordem"), corpo.get("limite"))
        return await responder(consulta, 422)

    app.post("/v1/sessoes/consultas")(consultar_pelo_corpo)       # para clientes e proxies que ainda não aceitam QUERY
    # [/livro:consulta_corpo]
