export type Parts = { before: string; quote: string; after: string };

/**
 * Cut a notice around its supporting sentence. The API counts whole characters, while JavaScript
 * counts some characters as two, so the text is cut as a list of characters.
 */
export function cut(body: string, source: { quote: string; start: number; end: number }): Parts | null {
  const letters = Array.from(body);
  const quote = letters.slice(source.start, source.end).join("");
  if (!quote || quote !== source.quote) return null; // the notice has changed since
  return {
    before: letters.slice(0, source.start).join(""),
    quote,
    after: letters.slice(source.end).join(""),
  };
}
