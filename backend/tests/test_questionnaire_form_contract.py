from __future__ import annotations

import json
import pathlib

_ROOT = pathlib.Path(__file__).resolve().parents[2]

CONTRACT_PATH = _ROOT / "shared" / "questionnaire-form-contract.json"

ANDROID_MAIN = (
    _ROOT
    / "android"
    / "app"
    / "src"
    / "main"
    / "java"
    / "com"
    / "designprototype"
    / "workshop"
    / "MainActivity.kt"
)

def contract() -> dict:
    assert CONTRACT_PATH.exists(), (
        f"{CONTRACT_PATH} is missing. It is the contract every assertion in this file is about; "
        "without it there is nothing to measure either client against, and deleting it is not a way "
        "to make a drift pass."
    )
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


def controls(client: str) -> dict[str, dict]:
    key = "component" if client == "web" else "composable"
    return {row[key]: row for row in contract()["controls"][client]}


def _strip_ts_comments(source: str) -> str:
    out: list[str] = []
    i, n = 0, len(source)
    while i < n:
        char = source[i]
        if char in "\"'`":
            quote = char
            out.append(char)
            i += 1
            while i < n:
                if source[i] == "\\":
                    out.append(source[i : i + 2])
                    i += 2
                    continue
                out.append(source[i])
                if source[i] == quote:
                    i += 1
                    break
                i += 1
            continue
        if char == "/" and source[i + 1 : i + 2] == "/":
            while i < n and source[i] != "\n":
                i += 1
            continue
        if char == "/" and source[i + 1 : i + 2] == "*":
            start = i
            i += 2
            while i + 1 < n and not (source[i] == "*" and source[i + 1] == "/"):
                i += 1
            i += 2
            out.append("\n" * source.count("\n", start, i))
            continue
        out.append(char)
        i += 1
    return "".join(out)


def _strip_kotlin_comments(source: str) -> str:
    out: list[str] = []
    i, n = 0, len(source)
    while i < n:
        three = source[i : i + 3]
        if three == '"""':
            end = source.find('"""', i + 3)
            end = n if end < 0 else end + 3
            out.append(source[i:end])
            i = end
            continue
        char = source[i]
        if char == '"':
            out.append(char)
            i += 1
            while i < n:
                if source[i] == "\\":
                    out.append(source[i : i + 2])
                    i += 2
                    continue
                out.append(source[i])
                if source[i] == '"':
                    i += 1
                    break
                i += 1
            continue
        if char == "/" and source[i + 1 : i + 2] == "/":
            while i < n and source[i] != "\n":
                i += 1
            continue
        if char == "/" and source[i + 1 : i + 2] == "*":
            depth, start = 0, i
            while i < n:
                if source[i : i + 2] == "/*":
                    depth += 1
                    i += 2
                    continue
                if source[i : i + 2] == "*/":
                    depth -= 1
                    i += 2
                    if depth == 0:
                        break
                    continue
                i += 1
            out.append("\n" * source.count("\n", start, i))
            continue
        out.append(char)
        i += 1
    return "".join(out)


def _balanced(source: str, start: int, opener: str, closer: str) -> str:
    assert source[start] == opener, (
        f"internal: _balanced was handed {source[start]!r} where {opener!r} was expected"
    )
    depth, i, n = 0, start, len(source)
    while i < n:
        char = source[i]
        if char == '"':
            i += 1
            while i < n:
                if source[i] == "\\":
                    i += 2
                    continue
                if source[i] == '"':
                    break
                i += 1
        elif char == opener:
            depth += 1
        elif char == closer:
            depth -= 1
            if depth == 0:
                return source[start : i + 1]
        i += 1
    raise AssertionError(f"unbalanced {opener}{closer} from offset {start}")


def test_the_contract_is_internally_consistent():
    spec = contract()
    kinds = {"text", "textarea", "select", "searchable-multiselect", "status", "richtext"}
    keys = [field["key"] for field in spec["fields"]]
    labels = [field["label"] for field in spec["fields"]]

    assert len(keys) == len(set(keys)), (
        f"{CONTRACT_PATH.name} declares the same key twice: "
        f"{sorted({key for key in keys if keys.count(key) > 1})}"
    )
    assert len(labels) == len(set(labels)), (
        f"{CONTRACT_PATH.name} declares the same label twice: "
        f"{sorted({label for label in labels if labels.count(label) > 1})}. Two boxes with one name "
        "on one form is a defect on the screen, not only in this file."
    )
    for field in spec["fields"]:
        assert field["control"] in kinds, (
            f"{CONTRACT_PATH.name} gives “{field['label']}” the control kind {field['control']!r}, "
            f"which is not one of {sorted(kinds)}. The vocabulary is closed: a new kind is a change "
            "both clients have to be able to draw, so add it here and say what draws it on each."
        )
        assert field["label"].strip() == field["label"] and field["label"], (
            f"{CONTRACT_PATH.name} declares the label {field['label']!r}, which is blank or padded. "
            "Labels are compared character for character between the two clients."
        )
        for client, key in (("web", "component"), ("android", "composable")):
            named = field[client][key]
            row = controls(client).get(named)
            assert row is not None, (
                f"{CONTRACT_PATH.name}'s “{field['label']}” says the {client} client draws it with "
                f"{named}, which is not in `controls.{client}`. Register it there with the kinds it "
                "draws and how it names itself, or the scanner cannot find this field at all."
            )
            assert field["control"] in row["kinds"], (
                f"{CONTRACT_PATH.name} declares “{field['label']}” as a {field['control']!r} "
                f"control and says the {client} client draws it with {named}, which "
                f"`controls.{client}` registers as {row['kinds']}. The contract contradicts itself: "
                "one of the two was edited alone."
            )

    for row in spec["controls"]["web"]:
        if row["labelFrom"] == "componentDefault":
            assert row.get("defaults"), (
                f"{CONTRACT_PATH.name} registers <{row['component']}> as labelling itself and gives "
                "no `defaults` to read the string out of. The scanner would report every field it "
                "draws as missing from the reference client."
            )

    for row in spec["controls"]["android"]:
        if row["labelFrom"] != "composableDefault":
            continue
        assert row.get("defaults"), (
            f"{CONTRACT_PATH.name} registers `{row['composable']}` as labelling itself and gives no "
            "`defaults` to find the string in. Name the file, the composable whose body holds the "
            "literal, and the literal — one entry per labelled box, in draw order."
        )
        for default in row["defaults"]:
            missing = [key for key in ("source", "symbol", "literal") if not default.get(key)]
            assert not missing, (
                f"{CONTRACT_PATH.name}: a `{row['composable']}` default is missing {missing}. All "
                "three are needed — the file to open, the composable on the hook, and the string a "
                "researcher reads on screen."
            )

    forbidden = {name for pin in spec["controlPins"] for name in pin["forbiddenAndroidComposables"]}
    for name in forbidden:
        row = controls("android").get(name)
        assert row is not None, (
            f"{CONTRACT_PATH.name} forbids {name} without registering it in `controls.android`. A "
            "forbidden widget that is not in the registry could be swapped in and reported as a "
            "MISSING FIELD rather than as the wall it is."
        )
        assert not (set(row["kinds"]) & kinds), (
            f"{CONTRACT_PATH.name} forbids {name} and registers it as drawing {row['kinds']}, which "
            "is a kind a field is allowed to declare. A forbidden control must not be reachable as a "
            "legitimate one — that is how it gets drawn back in under a contract that appears to "
            "permit it."
        )

    for extra in spec["alsoDrawn"]["android"] + spec["alsoDrawn"]["web"]:
        assert extra["label"] not in labels, (
            f"{CONTRACT_PATH.name} lists {extra['label']!r} both as a contract field and in "
            "`alsoDrawn`. The second is the register of controls that are deliberately NOT fields "
            "of this form; a label in both is how a field gets quietly excused from every assertion "
            "above."
        )
        assert extra.get("why"), (
            f"{CONTRACT_PATH.name} excuses the control {extra['label']!r} from the field list with "
            "no reason given. Every row in `alsoDrawn` has to say why it is not a field — that is "
            "the whole cost of the register, and it is meant to be paid when the control is added."
        )

    for row in spec["openDrifts"]["rows"]:
        assert row.get("edit") and row.get("found") and row.get("stillTrue"), (
            f"the `openDrifts` row {row.get('id')!r} is missing one of `stillTrue`, `found` or "
            "`edit`. A known-open problem with no measurement behind it cannot be asserted, and one "
            "with no edit beside it is a complaint rather than a handoff."
        )
