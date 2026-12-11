import hashlib
import json
from evaluate import run
from semantic import Hybrid, MiniLM, REVISION

model = MiniLM()
engine = Hybrid(model)
assert engine.search("INT-901", "public") == []
assert engine.search("INT-901", "admin") == ["INT-901"]
assert engine.search("what planet is outside the solar system?", "public", "vector") == []
report = {"model_revision": REVISION, "onnx_sha256": hashlib.sha256(model.model_file.read_bytes()).hexdigest(),
          "metrics": [run(mode=mode, engine=engine) for mode in ("keyword", "vector", "hybrid")]}
print(json.dumps(report, indent=2))
