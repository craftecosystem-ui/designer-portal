"use client";

export type LeftArtisan = { ids: string[]; names: string[]; place: string };

export function leftArtisanSentence(names: readonly string[]): string {
  const named = names.filter((name) => name.trim());
  const list = named.length < 2 ? (named[0] ?? "the artisan") : `${named.slice(0, -1).join(", ")} and ${named[named.length - 1]}`;
  return `No longer linked to ${list}.`;
}

export function UnlinkedArtisanNote({
  left,
  onLinkAgain
}: {
  left: LeftArtisan | null;
  onLinkAgain: (left: LeftArtisan) => void;
}) {
  if (!left) return null;
  return (
    <p role="status" className="mt-1 text-xs leading-5 text-ink-700">
      {leftArtisanSentence(left.names)}{" "}
      <button
        type="button"
        onClick={() => onLinkAgain(left)}
        className="font-medium text-purple-700 underline underline-offset-2 dark:text-purple-300"
      >
        Link again
      </button>
    </p>
  );
}
