import { expect, test } from "@playwright/test";

import {
  acceptRepositoryPicks
} from "@/components/media/mediaPicker";

test("the ceiling takes what fits and hands back the rest", () => {
  const picks = ["a", "b", "c", "d", "e"];
  expect(acceptRepositoryPicks({ picked: picks, room: 5 })).toEqual({ attach: picks, refused: [] });
  expect(acceptRepositoryPicks({ picked: picks, room: 2 })).toEqual({
    attach: ["a", "b"],
    refused: ["c", "d", "e"]
  });
  expect(acceptRepositoryPicks({ picked: picks, room: 0 })).toEqual({ attach: [], refused: picks });
});

test("a value already over its ceiling refuses everything rather than slicing negative", () => {
  expect(acceptRepositoryPicks({ picked: ["a", "b"], room: -3 })).toEqual({
    attach: [],
    refused: ["a", "b"]
  });
});
