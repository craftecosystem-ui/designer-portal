import { expect, test } from "@playwright/test";

import { DESIGNER_TRACK, DIRECTORATE_TRACK, INSPECTOR_TRACK, guideTracksFor } from "@/components/guide/tracks";
import type { User, UserRole } from "@/lib/types";

const user = (role: UserRole): User => ({ id: `u-${role}`, email: "a@b.c", name: role, role }) as User;

const ALL_ROLES: UserRole[] = [
  "MASTER_ADMIN",
  "ADMIN",
  "MINISTRY_ADMIN",
  "REGIONAL_DIRECTOR",
  "ASSISTANT_DIRECTOR",
  "PROFESSOR",
  "INSPECTOR",
  "DESIGNER",
  "RESEARCHER",
  "FIELD_CONTRIBUTOR",
  "CROWDSOURCE_VOLUNTEER"
];

const DECKS_BY_TIER: Record<UserRole, string[]> = {
  MASTER_ADMIN: [DESIGNER_TRACK.id, DIRECTORATE_TRACK.id, INSPECTOR_TRACK.id],
  ADMIN: [DESIGNER_TRACK.id, DIRECTORATE_TRACK.id, INSPECTOR_TRACK.id],
  MINISTRY_ADMIN: [DIRECTORATE_TRACK.id],
  REGIONAL_DIRECTOR: [DIRECTORATE_TRACK.id],
  ASSISTANT_DIRECTOR: [DIRECTORATE_TRACK.id],
  PROFESSOR: [DESIGNER_TRACK.id],
  INSPECTOR: [INSPECTOR_TRACK.id],
  DESIGNER: [DESIGNER_TRACK.id],
  RESEARCHER: [DESIGNER_TRACK.id],
  FIELD_CONTRIBUTOR: [DESIGNER_TRACK.id],
  CROWDSOURCE_VOLUNTEER: [DESIGNER_TRACK.id]
};

test("every tier may read exactly the decks the ruling gives it", () => {
  for (const role of ALL_ROLES) {
    expect(
      guideTracksFor(user(role)).map((track) => track.id),
      `${role} must be scoped to ${DECKS_BY_TIER[role].join(", ")}`
    ).toEqual(DECKS_BY_TIER[role]);
  }
  expect(Object.keys(DECKS_BY_TIER).sort(), "ALL_ROLES and DECKS_BY_TIER must be the same ladder").toEqual(
    [...ALL_ROLES].sort()
  );
});
