# Screen analytics

Every web page and every Android screen records how often it is opened, how long it stays in
front of the person, and the primary actions taken on it. This note says what is recorded, how a
new screen joins, and what CI holds.

## What is recorded

One `ScreenEvent` row per event, in the same collection plan as request usage
(`services/usage.plan_for_user`):

| Event | Stored as | Fields |
|---|---|---|
| A visit | `action = "view"` | screen name, time in front of the person (at most 30 minutes), when it started |
| A primary action | `action` = one word of `shared/analytics-actions.json` | screen name, when |

Each row also carries the app (`web` or `android`), the app version, the consent state and basis
of the plan, and the person only when the plan attributes. A person who refused records nothing;
withdrawing deletes their rows (`register_withdrawal_hook`). Signed-out events are accepted only
for screens marked `"public": true` in the registry, at most 20 per batch.

**Never recorded:** a record id, a path parameter, a query string, typed text, a file name. The
screen name is a fixed word from the registry; the server refuses any other.

A visit shorter than 250 ms is not sent: redirects and containers that hand over at once would
otherwise count as visits. Time stops when the tab is hidden or the app goes to the background and
a new visit starts when it returns.

## Screen names

`shared/screens/<area>.json`, one entry per screen:

```json
{"name": "questionnaire.session", "web": ["/questionnaire/sessions/[id]"], "android": ["Questionnaire:Workspace", "Edit:QUESTIONNAIRE"]}
```

- `name` matches `^[a-z][a-z0-9-]*(\.[a-z][a-z0-9-]*){0,3}$`, at most 64 characters, and is the
  same word on both clients and in both portals where the screen exists in both.
- `web` lists Next.js route patterns, exactly as the folders under `frontend/app` spell them,
  without route groups.
- `android` lists tokens: a `Screen` subclass name, `<Subclass>:<EntryMode>` for the four entry
  screens, `AdminHub:<AdminHubEntry>`, `Gate:<name>` for the sign-in doors, `Overlay:<name>`,
  `Dialog:<name>`, `Explorer:<name>` and `Questionnaire:<name>` for the surfaces drawn without a
  `Screen`.
- `"public": true` marks a screen reachable signed out.

## Actions

`shared/analytics-actions.json` holds the vocabulary and the request rules. A request the server
accepted becomes an action through the first rule whose method and route match
(`requestRules`, literal routes first; `{id}` matches one segment or part of one), unless it is
listed in `ignoredRequests`. The web client matches in `apiFetch` and in the download helpers; the
Android client matches in an OkHttp interceptor. A replayed outbox save is counted once, when it
is queued. Only three actions are sent by hand: `record` when a recorder starts, `share` when the
share sheet completes on the web or opens on Android, and `export` or `download` for a file built
or saved on the device.

## Delivery

| | Web | Android |
|---|---|---|
| Held in | memory | `filesDir/analytics/screen-events.json`, at most 1,000 events |
| Sent | every 30 s, and with `sendBeacon` when the tab is hidden | every 60 s while open, and when the app goes to the background |
| A failed send | stays queued for the next round | offline, 5xx, 408 and 429 wait for a connection in the `screen-events` WorkManager job |

A batch carries at most 200 events signed in and 20 signed out. Every event belongs to the
account that was signed in when it happened; events of another account are dropped, never sent
under the one now signed in. Android tracks the current screen with `TrackScreen(name)` and its
`ScreenTracker`; the web with `useScreenTracking` in the root layout.

## Adding a screen

1. Add the page or the `Screen` subclass.
2. Add its entry to `shared/screens/core.json` (or the area file your feature owns).
3. Android: override `analyticsName` on the subclass, from `ScreenNames`.
4. Run `python scripts/check_screen_registry.py --write` to regenerate the copies the clients and
   the server read, then `git add`.

## What CI holds

`scripts/check_screen_registry.py` runs in the Shared-file manifests job and fails when:

- a web page has no screen name, or a registry route has no page;
- an Android `Screen` subclass, entry mode, admin hub entry or required gate has no token, or a
  token names nothing;
- a subclass does not declare `analyticsName`, or declares a name other than its registry entry;
- the action vocabulary or a request rule is malformed, repeated or out of order;
- a generated copy is stale: `backend/app/data/screen_registry.json`,
  `frontend/lib/analytics/screenRegistry.ts`, and `analytics/ScreenNames.kt` and
  `analytics/RequestActions.kt` in the Android app.

`shared/screen-analytics.sha256` pins the files both portals hold byte for byte.

## Reading it

`/settings/usage/screens` (admins) shows visits over time, every action with the screens it
happened on, and every registered screen busiest first, split by app. Android shows the actions and
every screen at the end of Usage. A figure with one to four named people behind it is hidden, and when one app's share of a
screen is hidden the other app's is hidden too, so it cannot be worked out by subtraction.

| Route | Who |
|---|---|
| `POST /api/usage/app-screens/events` | anyone, 30 batches a minute per person or address, at most 200 events |
| `GET /api/usage/app-screens` | `require_usage_reader`; paged by `cursor` |
| `GET /api/usage/app-screens/timeline` | `require_usage_reader` |
| `GET /api/usage/app-actions` | `require_usage_reader` |
| `GET /api/usage/me/app-screens` | the signed-in person, their own rows only |

## How this document is kept true

The constants it quotes live in `backend/app/services/screen_usage.py` (batch size, signed-out
limit, the 30-minute and 7-day bounds) and `frontend/lib/analytics/screenTracker.ts` (the 250 ms
floor, the 30-second flush); the rules it describes are enforced by
`scripts/check_screen_registry.py`, which CI runs on every push. Where this file and those disagree,
the code is right and this file is the defect.
