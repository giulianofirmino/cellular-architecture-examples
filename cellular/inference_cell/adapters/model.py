from __future__ import annotations

import os

try:
    import numpy as np
    import onnxruntime as ort
except ImportError:
    from common.pending import pending
    np = pending("numpy", "pip install numpy")
    ort = pending("onnxruntime", "pip install onnxruntime")


# [book:ic_model]
FEATURES = ("purchases_24h", "seats_24h", "distinct_showtimes_24h", "refusals_24h")

class ModelOnnx:
    def __init__(self, folder: str = os.environ.get("FOLDER_MODEL", "/models/frauds")):
        self.version = os.environ["VERSION_MODEL"]
        self.showtime = ort.InferenceSession(f"{folder}/{self.version}.onnx")
        self.input = self.showtime.get_inputs()[0].name

    def predict(self, features: dict) -> float:
        vector = np.array([[float(features[f]) for f in FEATURES]], dtype=np.float32)
        _, probabilities = self.showtime.run(None, {self.input: vector})
        return float(probabilities[0][1])
# [/book:ic_model]
