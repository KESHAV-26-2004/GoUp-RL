import json
from pathlib import Path
import numpy as np


HYBRID_ACTIONS = (
    (0, 0),
    (1, 0),
    (2, 0),
    (0, 1),
    (1, 1),
    (2, 1),
)


class NumpyDQNPolicy:
    """Lightweight inference-only DQN policy using NumPy (no PyTorch needed)."""

    def __init__(self, json_path):
        data = json.loads(Path(json_path).read_text(encoding="utf-8"))
        self.id = data["id"]
        self.name = data["name"]
        self.w1_t = np.asarray(data["w1"], dtype=np.float32).T
        self.b1 = np.asarray(data["b1"], dtype=np.float32)
        self.w2_t = np.asarray(data["w2"], dtype=np.float32).T
        self.b2 = np.asarray(data["b2"], dtype=np.float32)
        self.w3_t = np.asarray(data["w3"], dtype=np.float32).T
        self.b3 = np.asarray(data["b3"], dtype=np.float32)

    def select_action(self, obs):
        x = np.asarray(obs, dtype=np.float32)
        h1 = np.maximum(0.0, x @ self.w1_t + self.b1)
        h2 = np.maximum(0.0, h1 @ self.w2_t + self.b2)
        q = h2 @ self.w3_t + self.b3
        return HYBRID_ACTIONS[int(np.argmax(q))]
