from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType

REGISTRY_FILE = Path(__file__).resolve().parents[1] / "data" / "screens.json"

DWELL_ACTIONS: frozenset[str] = frozenset({"view", "resume"})

SCREEN_CLIENTS: tuple[str, ...] = ("web", "android")


@dataclass(frozen=True, slots=True)
class RegisteredScreen:
    name: str
    label: str
    web: bool
    android: bool
    public: bool

    def clients(self) -> list[str]:
        return [client for client, present in (("web", self.web), ("android", self.android)) if present]


@dataclass(frozen=True, slots=True)
class ScreenRegistry:
    screens: tuple[RegisteredScreen, ...]
    actions: tuple[str, ...]
    by_name: Mapping[str, RegisteredScreen]

    def names(self) -> list[str]:
        return [screen.name for screen in self.screens]

    def find(self, name: str) -> RegisteredScreen | None:
        return self.by_name.get(name)

    def recorded_actions(self) -> list[str]:
        return [action for action in self.actions if action not in DWELL_ACTIONS]


@lru_cache(maxsize=1)
def screen_registry() -> ScreenRegistry:
    raw = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
    screens = tuple(
        RegisteredScreen(
            name=str(entry["name"]),
            label=str(entry["label"]),
            web=bool(entry.get("web")),
            android=bool(entry.get("android")),
            public=bool(entry.get("public")),
        )
        for entry in raw["screens"]
    )
    actions = tuple(str(action) for action in raw["actions"])
    missing = DWELL_ACTIONS - set(actions)
    if missing:
        raise ValueError(
            f"{REGISTRY_FILE} lists no {', '.join(sorted(missing))} action; time on screen needs both."
        )
    return ScreenRegistry(
        screens=screens,
        actions=actions,
        by_name=MappingProxyType({screen.name: screen for screen in screens}),
    )
