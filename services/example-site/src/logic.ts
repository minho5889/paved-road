// Logic for example-site — pure, judged, unit-tested. No DOM, no fetch.

export interface ApiStatus {
  ok: boolean;
  detail: string;
}

/** Decide the greeting line shown in the header. */
export function greeting(project: string): string {
  return `${project} — on the paved road`;
}

/** Decide how an /api/healthz probe result is presented. */
export function formatApiStatus(status: number | null, body: unknown): ApiStatus {
  if (status === null) return { ok: false, detail: "no api_service wired" };
  if (status === 200) return { ok: true, detail: `api healthy: ${JSON.stringify(body)}` };
  return { ok: false, detail: `api returned ${status}` };
}
