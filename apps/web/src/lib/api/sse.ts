/** One server-sent event. Comments (": ping" heartbeats) are dropped. */
export type SseEvent = { event: string; data: string };

/**
 * Incremental parser for `text/event-stream` (the WHATWG rules we need): events are separated by a
 * blank line; `event:` names it (default "message"); `data:` lines are joined with "\n"; lines that
 * start with ":" are comments. Accepts LF, CRLF and CR line endings, split anywhere across chunks.
 */
export class SseParser {
  private buffer = "";

  /** Feed a decoded chunk; returns the events it completed. */
  push(chunk: string): SseEvent[] {
    this.buffer += chunk;
    const out: SseEvent[] = [];
    const normalized = this.buffer.replace(/\r\n?/g, "\n");
    const blocks = normalized.split("\n\n");
    this.buffer = blocks.pop() ?? "";
    for (const block of blocks) {
      const ev = parseBlock(block);
      if (ev) out.push(ev);
    }
    return out;
  }

  /** Flush a final event that had no trailing blank line. */
  end(): SseEvent[] {
    const rest = this.buffer.replace(/\r\n?/g, "\n").trim();
    this.buffer = "";
    const ev = rest ? parseBlock(rest) : null;
    return ev ? [ev] : [];
  }
}

function parseBlock(block: string): SseEvent | null {
  let event = "message";
  const data: string[] = [];
  for (const line of block.split("\n")) {
    if (line === "" || line.startsWith(":")) continue;
    const colon = line.indexOf(":");
    const field = colon === -1 ? line : line.slice(0, colon);
    let value = colon === -1 ? "" : line.slice(colon + 1);
    if (value.startsWith(" ")) value = value.slice(1);
    if (field === "event") event = value;
    else if (field === "data") data.push(value);
  }
  return data.length ? { event, data: data.join("\n") } : null;
}

/** Read a fetch body as SSE events. */
export async function* readSse(body: ReadableStream<Uint8Array>): AsyncGenerator<SseEvent> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  const parser = new SseParser();
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      yield* parser.push(decoder.decode(value, { stream: true }));
    }
    yield* parser.push(decoder.decode());
    yield* parser.end();
  } finally {
    reader.releaseLock();
  }
}
