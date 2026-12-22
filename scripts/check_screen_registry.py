from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_DIR = ROOT / "shared" / "screens"
ACTIONS_FILE = ROOT / "shared" / "analytics-actions.json"
APP_DIR = ROOT / "frontend" / "app"
ANDROID_JAVA = ROOT / "android" / "app" / "src" / "main" / "java"
BACKEND_OUT = ROOT / "backend" / "app" / "data" / "screen_registry.json"
WEB_OUT = ROOT / "frontend" / "lib" / "analytics" / "screenRegistry.ts"

NAME_RE = re.compile(r"^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*){0,3}$")
NAME_MAX = 64
ACTION_RE = re.compile(r"^[a-z][a-z-]*$")
WEB_SEGMENT_RE = re.compile(r"^(\[[A-Za-z][A-Za-z0-9]*\]|[a-z0-9][a-z0-9._-]*)$")
TOKEN_RE = re.compile(r"^[A-Z][A-Za-z0-9]*(:[A-Z][A-Za-z0-9_]*)?$")
RULE_SEGMENT_RE = re.compile(r"^([A-Za-z0-9._-]*\{id\}[A-Za-z0-9._-]*|[A-Za-z0-9._-]+)$")
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
ENTRY_PLACES = ("Browse", "View", "Create", "Edit")
REQUIRED_GATES = ("Gate:SignIn", "Gate:UsageConsent", "Gate:Password")
ENTRY_KEYS = {"name", "web", "android", "public"}


@dataclass
class Registry:
    screens: list[dict] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    ignored: list[dict] = field(default_factory=list)
    rules: list[dict] = field(default_factory=list)


def load(problems: list[str]) -> Registry:
    registry = Registry()
    files = sorted(REGISTRY_DIR.glob("*.json"))
    if not files:
        problems.append(f"{REGISTRY_DIR.relative_to(ROOT).as_posix()} holds no registry file")
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            problems.append(f"{rel} is not readable JSON: {error}")
            continue
        if not isinstance(data, dict) or not isinstance(data.get("screens"), list) or set(data) != {"screens"}:
            problems.append(f'{rel} must be {{"screens": [...]}} and nothing else')
            continue
        for index, entry in enumerate(data["screens"]):
            where = f"{rel} entry {index}"
            if not isinstance(entry, dict) or not {"name", "web", "android"} <= set(entry) or not set(entry) <= ENTRY_KEYS:
                problems.append(f"{where} must have name, web and android (and may have public), nothing else")
                continue
            if not isinstance(entry["web"], list) or not isinstance(entry["android"], list):
                problems.append(f"{where}: web and android must be lists")
                continue
            if "public" in entry and not isinstance(entry["public"], bool):
                problems.append(f"{where}: public must be true or false")
                continue
            registry.screens.append({**entry, "file": rel})
    try:
        actions = json.loads(ACTIONS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        problems.append(f"shared/analytics-actions.json is not readable JSON: {error}")
        return registry
    if not isinstance(actions, dict) or set(actions) != {"actions", "ignoredRequests", "requestRules"}:
        problems.append("shared/analytics-actions.json must hold actions, ignoredRequests and requestRules")
        return registry
    registry.actions = list(actions["actions"])
    registry.ignored = list(actions["ignoredRequests"])
    registry.rules = list(actions["requestRules"])
    return registry


def check_names(registry: Registry, problems: list[str]) -> None:
    seen_names: dict[str, str] = {}
    seen_routes: dict[str, str] = {}
    seen_tokens: dict[str, str] = {}
    for entry in registry.screens:
        name = entry["name"]
        where = f"{entry['file']} {name!r}"
        if not isinstance(name, str) or not NAME_RE.match(name) or len(name) > NAME_MAX:
            problems.append(f"{where} breaks the screen-name grammar {NAME_RE.pattern} (at most {NAME_MAX} characters)")
        if name in seen_names:
            problems.append(f"{where} is also named in {seen_names[name]}")
        seen_names[name] = entry["file"]
        if not entry["web"] and not entry["android"]:
            problems.append(f"{where} names no web route and no Android token")
        for route in entry["web"]:
            if not isinstance(route, str) or not route.startswith("/") or (
                route != "/" and not all(WEB_SEGMENT_RE.match(part) for part in route[1:].split("/"))
            ):
                problems.append(f"{where} has a web route {route!r} that is not a route pattern like /artisans/[id]")
            if route in seen_routes:
                problems.append(f"{where} claims {route}, already claimed by {seen_routes[route]!r}")
            seen_routes[route] = name
        for token in entry["android"]:
            if not isinstance(token, str) or not TOKEN_RE.match(token):
                problems.append(f"{where} has an Android token {token!r} that is not like Dashboard, View:ARTISAN or Gate:SignIn")
            if token in seen_tokens:
                problems.append(f"{where} claims {token}, already claimed by {seen_tokens[token]!r}")
            seen_tokens[token] = name


def check_actions(registry: Registry, problems: list[str]) -> None:
    if not registry.actions or len(set(registry.actions)) != len(registry.actions):
        problems.append("shared/analytics-actions.json actions must be a non-empty list without repeats")
    for action in registry.actions:
        if not isinstance(action, str) or not ACTION_RE.match(action) or action == "view":
            problems.append(f"action {action!r} is not a lower-case word (and view is the visit itself, not an action)")
    seen: set[tuple[str, str]] = set()
    last_params = -1
    for kind, rows in (("ignoredRequests", registry.ignored), ("requestRules", registry.rules)):
        for row in rows:
            keys = {"method", "route", "action"} if kind == "requestRules" else {"method", "route"}
            if not isinstance(row, dict) or set(row) != keys:
                problems.append(f"{kind} entry {row!r} must have exactly {sorted(keys)}")
                continue
            method, route = row["method"], row["route"]
            if method not in METHODS:
                problems.append(f"{kind} {route}: method {method!r} is not one of {METHODS}")
            if not isinstance(route, str) or not route.startswith("/") or not all(
                RULE_SEGMENT_RE.match(part) for part in route[1:].split("/")
            ):
                problems.append(f"{kind} {route!r} is not an API route template with {{id}} for each parameter")
                continue
            if (method, route) in seen:
                problems.append(f"{kind} repeats {method} {route}")
            seen.add((method, route))
            if kind == "requestRules":
                if row["action"] not in registry.actions:
                    problems.append(f"requestRules {method} {route} names an action that is not in the vocabulary")
                params = route.count("{id}")
                if params < last_params:
                    problems.append(f"requestRules {method} {route} comes after a rule with more parameters; keep literal routes first")
                last_params = params


def web_routes() -> list[str]:
    routes = []
    for page in sorted(APP_DIR.rglob("page.tsx")):
        parts = [part for part in page.relative_to(APP_DIR).parent.parts if not (part.startswith("(") and part.endswith(")"))]
        routes.append("/" + "/".join(parts))
    return routes


def check_web(registry: Registry, problems: list[str]) -> int:
    claimed = {route: entry["name"] for entry in registry.screens for route in entry["web"]}
    pages = web_routes()
    for route in pages:
        if route not in claimed:
            problems.append(f"web page {route} has no screen name: add it to shared/screens/<area>.json")
    for route, name in claimed.items():
        if route not in pages:
            problems.append(f"{name!r} claims web route {route}, which has no page.tsx")
    return len(pages)


@dataclass
class Android:
    root: Path
    package: str
    subclasses: dict[str, str]
    entry_modes: list[str]
    admin_entries: list[str]


def matching_close(text: str, start: int, opening: str, closing: str) -> int:
    depth = 0
    index = start
    quote = False
    while index < len(text):
        char = text[index]
        if quote:
            if char == "\\":
                index += 2
                continue
            if char == '"':
                quote = False
        elif char == '"':
            quote = True
        elif char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return index
        index += 1
    raise ValueError(f"no closing {closing} after offset {start}")


def block_after(text: str, header: re.Pattern[str]) -> str:
    found = header.search(text)
    if not found:
        raise ValueError(f"{header.pattern} not found")
    opening = text.index("{", found.end() - 1)
    return text[opening + 1:matching_close(text, opening, "{", "}")]


def enum_constants(text: str, enum: str) -> list[str]:
    found = re.search(rf"enum class {enum}\s*\(", text)
    if not found:
        raise ValueError(f"enum class {enum} not found")
    after_args = matching_close(text, found.end() - 1, "(", ")")
    opening = text.index("{", after_args)
    body = text[opening + 1:matching_close(text, opening, "{", "}")]
    body = body.split(";", 1)[0]
    constants = []
    depth = 0
    item = ""
    for char in body:
        if char in "({":
            depth += 1
        elif char in ")}":
            depth -= 1
        if char == "," and depth == 0:
            constants.append(item)
            item = ""
        else:
            item += char
    constants.append(item)
    names = []
    for raw in constants:
        match = re.match(r"\s*([A-Z][A-Z0-9_]*)", raw)
        if match:
            names.append(match.group(1))
    return names


def screen_subclasses(text: str) -> dict[str, str]:
    body = block_after(text, re.compile(r"sealed interface Screen\s*\{"))
    subclasses: dict[str, str] = {}
    declaration = re.compile(r"(?m)^\s*(?:data\s+)?(?:object|class)\s+([A-Z][A-Za-z0-9]*)")
    position = 0
    while True:
        found = declaration.search(body, position)
        if not found:
            break
        name = found.group(1)
        cursor = found.end()
        if cursor < len(body) and body[cursor] == "(":
            cursor = matching_close(body, cursor, "(", ")") + 1
        rest = body[cursor:]
        supertype = re.match(r"\s*:\s*Screen\b", rest)
        if not supertype:
            position = cursor
            continue
        cursor += supertype.end()
        tail = body[cursor:]
        own = ""
        brace = re.match(r"[ \t]*\{", tail)
        if brace:
            start = cursor + brace.end() - 1
            end = matching_close(body, start, "{", "}")
            own = body[start + 1:end]
            cursor = end + 1
        subclasses[name] = own
        position = cursor
    return subclasses


def read_android(problems: list[str]) -> Android | None:
    activities = sorted(ANDROID_JAVA.rglob("MainActivity.kt"))
    if len(activities) != 1:
        problems.append(f"expected one MainActivity.kt under {ANDROID_JAVA.relative_to(ROOT).as_posix()}, found {len(activities)}")
        return None
    activity = activities[0]
    package_dir = activity.parent
    package = package_dir.relative_to(ANDROID_JAVA).as_posix().replace("/", ".")
    text = activity.read_bytes().decode("utf-8")
    try:
        return Android(
            root=package_dir,
            package=package,
            subclasses=screen_subclasses(text),
            entry_modes=enum_constants(text, "EntryMode"),
            admin_entries=enum_constants(text, "AdminHubEntry"),
        )
    except ValueError as error:
        problems.append(f"MainActivity.kt could not be read: {error}")
        return None


def android_tokens_required(android: Android) -> list[str]:
    tokens: list[str] = list(REQUIRED_GATES)
    for name in android.subclasses:
        if name in ENTRY_PLACES:
            tokens += [f"{name}:{mode}" for mode in android.entry_modes]
        elif name == "AdminHub":
            tokens.append("AdminHub")
            tokens += [f"AdminHub:{entry}" for entry in android.admin_entries]
        else:
            tokens.append(name)
    return tokens


def check_android(registry: Registry, android: Android, problems: list[str]) -> int:
    claimed = {token: entry["name"] for entry in registry.screens for token in entry["android"]}
    required = android_tokens_required(android)
    for token in required:
        if token not in claimed:
            problems.append(f"Android screen {token} has no screen name: add it to shared/screens/<area>.json")
    known_kinds = set(ENTRY_PLACES) | {"AdminHub"}
    for token, name in claimed.items():
        kind, _, key = token.partition(":")
        if not key and kind not in android.subclasses:
            problems.append(f"{name!r} claims Android token {token}, but Screen has no subclass {kind}")
        if key and kind in known_kinds and token not in required:
            problems.append(f"{name!r} claims Android token {token}, which no Screen subclass and enum value produce")
    names_by_token = claimed
    for subclass, body in android.subclasses.items():
        declared = re.search(r"\banalyticsName\b", body)
        if not declared:
            problems.append(f"Screen.{subclass} declares no analyticsName")
            continue
        literals = re.findall(r'"([^"\\]*)"', body[declared.start():])
        expected = {names_by_token.get(subclass)} if subclass not in ENTRY_PLACES else set()
        for literal in literals:
            if subclass in ENTRY_PLACES or literal in ENTRY_PLACES:
                continue
            if literal not in expected:
                problems.append(
                    f"Screen.{subclass} names itself {literal!r}, but shared/screens gives token {subclass} the name {names_by_token.get(subclass)!r}"
                )
        if not literals and "ScreenNames." not in body:
            problems.append(f"Screen.{subclass} must name itself with a string literal or a ScreenNames lookup")
    return len(set(required))


def kotlin_constant(token: str) -> str:
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", token.replace(":", "_")).upper()


def render_backend(registry: Registry) -> str:
    data = {
        "actions": registry.actions,
        "screens": [
            {"name": entry["name"], "public": bool(entry.get("public", False))}
            for entry in sorted(registry.screens, key=lambda item: item["name"])
        ],
    }
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def ts_list(items: list[str], indent: str = "  ") -> str:
    return ",\n".join(f"{indent}{item}" for item in items)


def render_web(registry: Registry) -> str:
    names = sorted(entry["name"] for entry in registry.screens)
    routes = sorted((route, entry["name"]) for entry in registry.screens for route in entry["web"])
    public = sorted(entry["name"] for entry in registry.screens if entry.get("public"))
    rules = [f'[{json.dumps(rule["method"])}, {json.dumps(rule["route"])}, {json.dumps(rule["action"])}]' for rule in registry.rules]
    ignored = [f'[{json.dumps(row["method"])}, {json.dumps(row["route"])}]' for row in registry.ignored]
    return "\n".join([
        "export const SCREEN_NAMES = [",
        ts_list([json.dumps(name) for name in names]),
        "] as const;",
        "",
        "export type ScreenName = (typeof SCREEN_NAMES)[number];",
        "",
        "export const PUBLIC_SCREENS: ReadonlySet<ScreenName> = new Set<ScreenName>([",
        ts_list([json.dumps(name) for name in public]),
        "]);",
        "",
        "export const SCREEN_ROUTES: ReadonlyArray<readonly [string, ScreenName]> = [",
        ts_list([f"[{json.dumps(route)}, {json.dumps(name)}]" for route, name in routes]),
        "];",
        "",
        "export const SCREEN_ACTIONS = [",
        ts_list([json.dumps(action) for action in registry.actions]),
        "] as const;",
        "",
        "export type ScreenAction = (typeof SCREEN_ACTIONS)[number];",
        "",
        "export const IGNORED_REQUESTS: ReadonlyArray<readonly [string, string]> = [",
        ts_list(ignored),
        "];",
        "",
        "export const REQUEST_RULES: ReadonlyArray<readonly [string, string, ScreenAction]> = [",
        ts_list(rules),
        "];",
        "",
    ])


def render_names(registry: Registry, android: Android) -> str:
    by_token = {token: entry["name"] for entry in registry.screens for token in entry["android"]}
    constants = sorted(
        (kotlin_constant(token), name) for token, name in by_token.items()
        if ":" in token and token.split(":", 1)[0] not in set(ENTRY_PLACES) | {"AdminHub"}
    )
    entries = sorted((token, name) for token, name in by_token.items() if token.split(":", 1)[0] in ENTRY_PLACES and ":" in token)
    admin = sorted((token.split(":", 1)[1], name) for token, name in by_token.items() if token.startswith("AdminHub:"))
    lines = [
        f"package {android.package}.analytics",
        "",
        "internal object ScreenNames {",
    ]
    lines += [f'    const val {constant} = "{name}"' for constant, name in constants]
    lines += [
        "",
        "    fun entry(place: String, key: String): String = ENTRY.getValue(\"$place:$key\")",
        "",
        "    fun adminHub(key: String): String = ADMIN_HUB.getValue(key)",
        "",
        "    private val ENTRY: Map<String, String> = mapOf(",
        ",\n".join(f'        "{token}" to "{name}"' for token, name in entries),
        "    )",
        "",
        "    private val ADMIN_HUB: Map<String, String> = mapOf(",
        ",\n".join(f'        "{key}" to "{name}"' for key, name in admin),
        "    )",
        "}",
        "",
    ]
    return "\n".join(lines)


def render_rules(registry: Registry, android: Android) -> str:
    lines = [
        f"package {android.package}.analytics",
        "",
        "internal object RequestActions {",
        "    val ACTIONS: List<String> = listOf(",
        ",\n".join(f'        "{action}"' for action in registry.actions),
        "    )",
        "",
        "    val IGNORED: List<Pair<String, String>> = listOf(",
        ",\n".join(f'        "{row["method"]}" to "{row["route"]}"' for row in registry.ignored),
        "    )",
        "",
        "    val RULES: List<Triple<String, String, String>> = listOf(",
        ",\n".join(f'        Triple("{rule["method"]}", "{rule["route"]}", "{rule["action"]}")' for rule in registry.rules),
        "    )",
        "}",
        "",
    ]
    return "\n".join(lines)


def outputs(registry: Registry, android: Android | None) -> dict[Path, str]:
    result = {BACKEND_OUT: render_backend(registry), WEB_OUT: render_web(registry)}
    if android is not None:
        result[android.root / "analytics" / "ScreenNames.kt"] = render_names(registry, android)
        result[android.root / "analytics" / "RequestActions.kt"] = render_rules(registry, android)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Every web page and Android screen has a registered screen name.")
    parser.add_argument("--write", action="store_true", help="regenerate the backend, web and Android copies")
    args = parser.parse_args()
    problems: list[str] = []
    registry = load(problems)
    check_names(registry, problems)
    check_actions(registry, problems)
    pages = check_web(registry, problems)
    android = read_android(problems)
    tokens = check_android(registry, android, problems) if android else 0
    for path, text in outputs(registry, android).items():
        rel = path.relative_to(ROOT).as_posix()
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        elif not path.is_file() or path.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
            problems.append(f"{rel} is stale: run python scripts/check_screen_registry.py --write")
    if problems:
        for problem in problems:
            print(f"FAIL  {problem}")
        print(f"{len(problems)} problem(s).")
        return 1
    print(
        f"screen registry OK: {len(registry.screens)} screens, {pages} web pages, "
        f"{tokens} Android screens, {len(registry.rules)} request rules"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
