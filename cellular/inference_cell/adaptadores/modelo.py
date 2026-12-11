"""A porta Modelo: o classificador treinado fora da célula e publicado em ONNX pelo pipeline de treino."""
from __future__ import annotations

import os

try:
    import numpy as np
    import onnxruntime as ort                           # pip install onnxruntime
except ImportError:
    from comum.pendente import pendente
    np = pendente("numpy", "pip install numpy")
    ort = pendente("onnxruntime", "pip install onnxruntime")


# [livro:ic_modelo]
FEATURES = ("compras_24h", "assentos_24h", "sessoes_distintas_24h", "recusas_24h")   # a ordem do treino

class ModeloOnnx:
    """Um classificador exportado para ONNX, por exemplo do scikit-learn, sem zipmap."""
    def __init__(self, pasta: str = os.environ.get("MODELO_PASTA", "/modelos/fraudes")):
        self.versao = os.environ["MODELO_VERSAO"]       # trocar de versão é configuração, e não código
        self.sessao = ort.InferenceSession(f"{pasta}/{self.versao}.onnx")
        self.entrada = self.sessao.get_inputs()[0].name

    def prever(self, features: dict) -> float:
        vetor = np.array([[float(features[f]) for f in FEATURES]], dtype=np.float32)
        _, probabilidades = self.sessao.run(None, {self.entrada: vetor})
        return float(probabilidades[0][1])              # a probabilidade da classe "fraude"
# [/livro:ic_modelo]
