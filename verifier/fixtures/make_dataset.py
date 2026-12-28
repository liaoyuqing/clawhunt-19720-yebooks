"""Write a verifier dataset to JSON for `python -m app.seed_cli --data`."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dataset import build_dataset  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", choices=["hidden", "volume"], required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    target = Path(args.out).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(build_dataset(args.kind), ensure_ascii=False), encoding="utf-8")
    print(str(target))


if __name__ == "__main__":
    main()

