"""Ecossistema Cellular do Nosso Cinema. Coloca a biblioteca signals no caminho de importação.

Cada pasta é um tipo de célula. O modelo e os casos de uso da célula são os mesmos em todos os
estilos (os das células de domínio são o núcleo, em nosso_cinema/); o que muda de um estilo para
outro são só os adaptadores, um módulo por estilo em adaptadores/.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "signal_driven"))   # a biblioteca signals
