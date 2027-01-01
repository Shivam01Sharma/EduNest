export type ServerEvent = { kind: string; data: unknown };

/** Collects pieces of a server-sent event stream and gives back the events that are complete. */
export function eventReader() {
  let waiting = "";
  return (piece: string): ServerEvent[] => {
    const blocks = (waiting + piece).split("\n\n");
    waiting = blocks.pop() ?? "";
    return blocks.flatMap((block) => {
      const kind = block.match(/^event: (.+)$/m)?.[1];
      const data = block.match(/^data: (.+)$/m)?.[1];
      return kind && data ? [{ kind, data: JSON.parse(data) as unknown }] : [];
    });
  };
}
