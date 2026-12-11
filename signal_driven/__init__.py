"""Ecossistema Signal-Driven do Nosso Cinema. Coloca a biblioteca signals (Signal Client) no caminho de importação.

signals/ é uma cópia da biblioteca do repositório signal-driven-fabric, onde também estão o Signal
Registry, os Signal Subscribers e o Signal Supervisor, a implementação de referência do Signal Stream.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
