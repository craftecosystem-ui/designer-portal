import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "shared" / "screens.json"
BACKEND_COPY = ROOT / "backend" / "app" / "data" / "screens.json"
WEB_OUT = ROOT / "frontend" / "lib" / "screens" / "registry.generated.ts"
WEB_PAGES = ROOT / "frontend" / "app"
ANDROID_SOURCES = ROOT / "android" / "app" / "src" / "main" / "java"
NAME_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$")
ACTION_RE = re.compile(r"^[a-z][a-z_]*$")
ROUTE_SEGMENT_RE = re.compile(r"^([a-z0-9][a-z0-9-]*|\[[A-Za-z][A-Za-z0-9]*\])$")
MAX_NAME = 64


def android_root() -> Path:
    activities = sorted(ANDROID_SOURCES.rglob("MainActivity.kt"))
    if len(activities) != 1:
        raise SystemExit(f"expected one MainActivity.kt under {ANDROID_SOURCES}, found {len(activities)}")
    return activities[0].parent


def android_package() -> str:
    return ".".join(android_root().relative_to(ANDROID_SOURCES).parts)


def android_out() -> Path:
    return android_root() / "analytics" / "ScreenRegistry.kt"


def page_routes() -> list[str]:
    routes = []
    for page in WEB_PAGES.rglob("page.tsx"):
        parts = [
            part for part in page.relative_to(WEB_PAGES).parent.parts
            if not (part.startswith("(") and part.endswith(")"))
        ]
        routes.append("/" + "/".join(parts))
    return sorted(routes)


def registry_problems(data: dict) -> list[str]:
    found: list[str] = []
    if data.get("contract") != "screens" or data.get("version") != 1:
        found.append("shared/screens.json must declare contract 'screens' and version 1")
    actions = data.get("actions") or []
    if len(actions) != len(set(actions)):
        found.append("an action is listed twice")
    found.extend(f"action {a!r} is not a lower-case word" for a in actions if not ACTION_RE.match(a))
    for required in ("view", "resume"):
        if required not in actions:
            found.append(f"the actions must include {required!r}")
    names: set[str] = set()
    routes: dict[str, str] = {}
    constants: dict[str, str] = {}
    for screen in data.get("screens") or []:
        name = screen.get("name", "")
        if not NAME_RE.match(name) or len(name) > MAX_NAME:
            found.append(f"{name!r} is not a dotted lower-case screen name of at most {MAX_NAME} characters")
        if name in names:
            found.append(f"{name!r} is registered twice")
        names.add(name)
        constant = constant_of(name)
        if constant in constants and constants[constant] != name:
            found.append(f"{name!r} and {constants[constant]!r} give the same Android name {constant}")
        constants[constant] = name
        if not str(screen.get("label", "")).strip():
            found.append(f"{name!r} has no label")
        web = screen.get("web") or []
        if not web and not screen.get("android"):
            found.append(f"{name!r} is on neither web nor Android")
        for route in web:
            if route != "/" and not all(ROUTE_SEGMENT_RE.match(part) for part in route.split("/")[1:]):
                found.append(f"{route!r} on {name!r} is not a page route")
            if route in routes:
                found.append(f"{route!r} is registered for both {routes[route]!r} and {name!r}")
            routes[route] = name
    pages = set(page_routes())
    found.extend(
        f"frontend/app{route}/page.tsx has no screen name: add {route!r} to a screen in shared/screens.json"
        for route in sorted(pages - set(routes))
    )
    found.extend(
        f"{route!r} on {routes[route]!r} has no page.tsx under frontend/app"
        for route in sorted(set(routes) - pages)
    )
    return found


def constant_of(name: str) -> str:
    return name.replace(".", "_").upper()


def listed(items: list[str], indent: str) -> list[str]:
    return [f"{indent}{item}," for item in items[:-1]] + [f"{indent}{item}" for item in items[-1:]]


def web_text(data: dict) -> str:
    named = [s for s in data["screens"] if s.get("web")]
    lines = [
        "export const SCREEN_ACTIONS = [",
        *listed([f'"{action}"' for action in data["actions"]], "  "),
        "] as const;",
        "",
        "export type ScreenAction = (typeof SCREEN_ACTIONS)[number];",
        "",
        "export const SCREEN_NAMES = [",
        *listed([f'"{s["name"]}"' for s in named], "  "),
        "] as const;",
        "",
        "export type ScreenName = (typeof SCREEN_NAMES)[number];",
        "",
        "export const SCREEN_ROUTES: ReadonlyArray<readonly [string, ScreenName]> = [",
        *listed([f'["{route}", "{s["name"]}"]' for s in named for route in s["web"]], "  "),
        "];",
        "",
        "export const PUBLIC_SCREENS: ReadonlySet<ScreenName> = new Set<ScreenName>([",
        *listed([f'"{s["name"]}"' for s in named if s.get("public")], "  "),
        "]);",
        "",
    ]
    return "\n".join(lines)


def android_text(data: dict) -> str:
    screens = [s for s in data["screens"] if s.get("android")]
    lines = [
        f"package {android_package()}.analytics",
        "",
        "enum class ScreenId(val wire: String) {",
        *listed([f'{constant_of(s["name"])}("{s["name"]}")' for s in screens], "    "),
        "}",
        "",
        "enum class ScreenAction(val wire: String) {",
        *listed([f'{constant_of(action)}("{action}")' for action in data["actions"]], "    "),
        "}",
        "",
    ]
    return "\n".join(lines)


def outputs(raw: str, data: dict) -> dict[Path, str]:
    return {
        BACKEND_COPY: raw,
        WEB_OUT: web_text(data),
        android_out(): android_text(data),
    }


def read_text(path: Path) -> str | None:
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n") if path.is_file() else None


def main() -> int:
    parser = argparse.ArgumentParser(description="Check or regenerate the screen registry and its copies.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="fail when a page or a copy is out of step")
    mode.add_argument("--write", action="store_true", help="rewrite the generated copies")
    args = parser.parse_args()

    raw = REGISTRY.read_bytes().decode("utf-8").replace("\r\n", "\n")
    data = json.loads(raw)
    found = registry_problems(data)
    for path, text in outputs(raw, data).items():
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        elif read_text(path) != text:
            found.append(
                f"{path.relative_to(ROOT).as_posix()} is stale. Run: python scripts/tools/screen_registry.py --write"
            )
    if found:
        print("\n".join(found), file=sys.stderr)
        return 1
    screens = data["screens"]
    web = sum(1 for s in screens if s.get("web"))
    android = sum(1 for s in screens if s.get("android"))
    print(
        f"screen registry OK: {len(screens)} screens, {web} on web covering {len(page_routes())} pages, "
        f"{android} on Android"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
