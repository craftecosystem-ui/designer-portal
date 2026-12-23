# An artisan registered inside a questionnaire session is placed at their home district's centre

**Date:** 2026-12-23.
**Status:** in force, in both portals' Android apps.
**Applies to:** Register artisan on the questionnaire start sheet, and Edit and send on a refused registration in the Not sent tray.

## Context

The server refuses an artisan without a location that names a state and a district in that state, and without a craft. The rules are `require_location` in `backend/app/schemas/common.py` and `require_craft` in `backend/app/schemas/records.py`. The location also needs a latitude and a longitude.

The in-session dialog sent none of these. Every registration made there was refused with a 422, and the session queued behind it never uploaded.

The owner's rule is that an artisan's location is their home address. It must never come from the workshop venue, the session's place, or the phone's GPS at the venue.

## Options

1. **Open the full artisan form.** It already sends a location and a craft. But it saves through the general offline outbox, which is a second chain beside the session's outbox. It also fills an empty state and district from the phone's position, which here is the venue.
2. **Have the dialog collect home state, district and craft.** The session keeps one ordered chain. This is the option chosen.

## The choice

- The dialog asks for:
  - the home state and district, picked from the same district list the server checks;
  - the craft, picked from the cached craft list.
- The coordinates are the centre of that district. They come from the bundled `android/app/src/main/assets/district-centres.json`, so registration works with no connection.
- The body marks how precise the point is: `extraMetadata.pinPrecision` is `district`, or `state` for the three Delhi districts that have no boundary of their own.
- No map pin (`subjectLatitude`, `subjectLongitude`) is sent, because nobody dropped one.
- The 2026-12-13 clean-up used the same convention when it moved 27 artisans off the venue and onto their homes.

## What follows

- `scripts/tools/district_centres.py` builds the asset from three sources:
  - `backend/app/services/address.py`;
  - `backend/app/data/lgd_register.json`;
  - the district centroids.
- When a district has no centroid, the script uses the centroid of the district it was carved from (`district_lineage.py`). When that fails too, it uses the centre of the state.
- The Shared-file manifests job runs the script with `--check`.
- The asset is pinned by `shared/android-common.sha256`.
- A registration that an older build queued without these fields shows "Add their home state, district and craft, then send." in the tray. Edit and send rewrites its body. It gets a new idempotency key when the body changed, and the session behind it then sends in order.
- The dialog no longer offers "Aadhaar not shared" in designer-portal, because this server requires the number. The Field Repository still offers it.

## How this document is kept true

The body is held by the `artisanRegisteredInSession` sample in `shared/request-contract-samples.json`, which each Android app's `RequestContractFixturesTest` builds through `QuestionnairePortal.artisanCreateJson` and `backend/tests/test_request_dto_contract.py` validates against the create route. The asset is held by `scripts/tools/district_centres.py --check` in the Shared-file manifests job. Change this page when the dialog, the asset or the server's rules change.
