from __future__ import annotations

import sys

import onnx


def without_stamp(path: str) -> tuple[str, bytes]:
    model = onnx.load(path, load_external_data=False)
    stamp = f"{model.producer_name} {model.producer_version}".strip() or "no producer"
    model.producer_name = ""
    model.producer_version = ""
    return stamp, model.SerializeToString(deterministic=True)


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: same_model.py PUBLISHED.onnx BUILT.onnx", file=sys.stderr)
        return 2
    published_stamp, published = without_stamp(sys.argv[1])
    built_stamp, built = without_stamp(sys.argv[2])
    same = published == built
    verdict = "the same graph and weights" if same else "different models"
    print(f"{verdict}: published by {published_stamp}, built by {built_stamp}")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
