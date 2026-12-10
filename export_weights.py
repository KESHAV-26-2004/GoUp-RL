import json
from pathlib import Path
import torch

MODELS = [
    {
        "id": "model_1",
        "path": r"K:\PYTHON\Pygame\GO_UP_re_26\some_selected_ones\stage2222\best_model.pt",
        "name": "Stage22-2175ep",
        "meta": "2,175 ep • Stage 22 (800 max steps)",
    },
    {
        "id": "model_2",
        "path": r"K:\PYTHON\Pygame\GO_UP_re_26\some_selected_ones\stage22222_old\best_model.pt",
        "name": "Stage22-2425ep-Old",
        "meta": "2,425 ep • Stage 22 (800 max steps)",
    },
    {
        "id": "model_3",
        "path": r"K:\PYTHON\Pygame\GO_UP_re_26\some_selected_ones\stage22_25_sideproblem\best_model.pt",
        "name": "Stage22-2425ep-SideFix",
        "meta": "2,425 ep • Stage 22 (2,000 max steps)",
    },
    {
        "id": "model_4",
        "path": r"K:\PYTHON\Pygame\GO_UP_re_26\training_runs\stage222\best_train_model.pt",
        "name": "Stage222-2700ep",
        "meta": "2,700 ep • Stage 222 (10,000 max steps)",
    },
]


def round_nested(obj, decimals=6):
    if isinstance(obj, list):
        return [round_nested(x, decimals) for x in obj]
    return round(float(obj), decimals)


def main():
    out_dir = Path("web/models_json")
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []

    for m in MODELS:
        ckpt = torch.load(m["path"], map_location="cpu", weights_only=False)
        sd = ckpt["online_net"]
        extra = ckpt.get("extra", {})
        payload = {
            "id": m["id"],
            "name": m["name"],
            "meta": m["meta"],
            "extra": extra,
            "w1": round_nested(sd["model.0.weight"].tolist()),
            "b1": round_nested(sd["model.0.bias"].tolist()),
            "w2": round_nested(sd["model.2.weight"].tolist()),
            "b2": round_nested(sd["model.2.bias"].tolist()),
            "w3": round_nested(sd["model.4.weight"].tolist()),
            "b3": round_nested(sd["model.4.bias"].tolist()),
        }
        out_path = out_dir / f"{m['id']}.json"
        out_path.write_text(json.dumps(payload, separators=(",", ":")))
        size_kb = out_path.stat().st_size / 1024
        print(f"Exported {m['id']} ({m['name']}) -> {out_path} ({size_kb:.1f} KB) | extra={extra}")
        manifest.append({
            "id": m["id"],
            "name": m["name"],
            "meta": m["meta"],
            "extra": extra,
        })

    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
