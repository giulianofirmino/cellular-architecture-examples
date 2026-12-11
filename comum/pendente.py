"""Marcador para o que ainda será implementado.

Os exemplos do livro chamam clientes, repositórios e serviços que só existirão quando
cada ecossistema for montado. `pendente("nome", "o que é")` cria um objeto com esse nome
que aceita qualquer atributo ou chamada e, ao ser usado de fato, avisa o que falta.
"""


class Pendente:
    def __init__(self, nome: str, descricao: str = ""):
        self._nome, self._descricao = nome, descricao

    def __getattr__(self, attr):
        return Pendente(f"{self._nome}.{attr}", self._descricao)

    def __call__(self, *args, **kwargs):
        raise NotImplementedError(f"{self._nome}: a implementar ({self._descricao})")

    def __repr__(self):
        return f"<pendente {self._nome}>"


def pendente(nome: str, descricao: str = "") -> Pendente:
    return Pendente(nome, descricao)
