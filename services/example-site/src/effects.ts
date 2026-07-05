// Effects for example-site: everything that touches the world (DOM, fetch, streams).
// Logic lives in logic.ts; this file should stay boring.

import { formatApiStatus, greeting, type ApiStatus } from "./logic";

/** Probe the wired api (CloudFront routes /api/* to it), if any. */
async function probeApi(): Promise<ApiStatus> {
  try {
    const res = await fetch("/api/healthz");
    return formatApiStatus(res.status, await res.json().catch(() => null));
  } catch {
    return formatApiStatus(null, null);
  }
}

/** Parse an SSE stream from a fetch body — for streaming AI endpoints. */
export async function* sseEvents(body: ReadableStream<Uint8Array>) {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let sep: number;
    while ((sep = buffer.indexOf("\n\n")) >= 0) {
      const frame = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      let event = "message";
      let data = "";
      for (const line of frame.split("\n")) {
        if (line.startsWith("event: ")) event = line.slice(7).trim();
        else if (line.startsWith("data: ")) data += line.slice(6);
      }
      if (data) yield { event, data: JSON.parse(data) };
    }
  }
}

export async function mount(root: HTMLElement): Promise<void> {
  root.innerHTML = `<h1>${greeting("example-site")}</h1><p id="api"></p>`;
  const status = await probeApi();
  const p = root.querySelector("#api") as HTMLElement;
  p.textContent = status.detail;
  p.className = status.ok ? "ok" : "off";
}
