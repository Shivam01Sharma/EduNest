import "server-only";

import { readFileSync } from "node:fs";
import path from "node:path";
import { cookies, headers } from "next/headers";
import { notFound, redirect } from "next/navigation";
import { cache } from "react";
import type { Done, Me, Role, School, Wall, WallAnswer } from "./types";

export const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";
export const SESSION = "edunest_session";

export class ApiError extends Error {
  constructor(public status: number) {
    super(`The API answered ${status}`);
  }
}

/** Read from the API as the person who is logged in. Sends the session cookie and nothing else. */
export async function get<T>(route: string): Promise<T> {
  const token = (await cookies()).get(SESSION)?.value;
  if (!token) redirect("/login?ended=1");
  const response = await fetch(`${API_URL}/api${route}`, {
    headers: { cookie: `${SESSION}=${token}` },
    cache: "no-store",
  });
  if (response.status === 401) redirect("/login?ended=1");
  if (!response.ok) throw new ApiError(response.status);
  return response.json() as Promise<T>;
}

export const getMe = cache(async () => {
  const me = await get<Me>("/auth/me");
  if (me.must_change_password) redirect("/new-password");
  return me;
});
export const getSchool = cache(() => get<School>("/school"));

/** Shows "no such page" to everyone else. The API refuses them too. */
export async function only(...roles: Role[]): Promise<Me> {
  const me = await getMe();
  if (!roles.includes(me.role)) notFound();
  return me;
}

/** Only code on the server calls this. In development the value comes from the project's .env. */
export function demoPassword(): string {
  if (process.env.DEMO_PASSWORD) return process.env.DEMO_PASSWORD;
  const file = path.join(/* turbopackIgnore: true */ process.cwd(), "..", ".env");
  const line = readFileSync(file, "utf8").match(/^DEMO_PASSWORD=(.*)$/m);
  if (!line?.[1]) throw new Error("DEMO_PASSWORD is not set");
  return line[1].trim().replace(/^(["'])(.*)\1$/, "$2");
}

/** Change something in the API as the person who is logged in. `problem` can be shown to them. */
export async function change<T = null>(method: string, route: string, body?: unknown): Promise<Done<T>> {
  const token = (await cookies()).get(SESSION)?.value;
  if (!token) redirect("/login?ended=1");
  let response: Response;
  try {
    response = await fetch(`${API_URL}/api${route}`, {
      method,
      headers: { cookie: `${SESSION}=${token}`, "content-type": "application/json", ...visitor(await headers()) },
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: "no-store",
    });
  } catch {
    return { problem: "The school is not answering. Please try again in a minute." };
  }
  if (response.status === 401) redirect("/login?ended=1");
  const answer = response.status === 204 ? null : await response.json().catch(() => null);
  if (response.ok) return { data: answer as T };
  return { problem: said(answer?.detail) };
}

/** The API's own words: one sentence, or the first of a list of wrong fields. */
function said(detail: unknown): string {
  const words = Array.isArray(detail) ? (detail[0] as { msg?: string })?.msg : detail;
  if (typeof words !== "string") return "This was not saved. Please try again.";
  return `${words.replace(/^Value error, /, "")}.`.replace(/([.?!])\.$/, "$1");
}

/** True if the request comes from a page of this site. */
export function sameOrigin(request: Request): boolean {
  const origin = request.headers.get("origin");
  return Boolean(origin) && URL.parse(origin!)?.host === request.headers.get("host");
}

/** The visitor's address, for the API's request limit. The last one was added nearest to us. */
export function visitor(given: Headers): Record<string, string> {
  const address = given.get("x-forwarded-for")?.split(",").at(-1)?.trim();
  return address ? { "x-forwarded-for": address } : {};
}

/** Ask the public Wall. No cookie is sent, so a visitor's own login plays no part. */
export async function askWall(route: string, method = "GET"): Promise<Response> {
  return fetch(`${API_URL}/api/wall${route}`, {
    method,
    headers: visitor(await headers()),
    cache: "no-store",
  });
}

/** What the page shows first, or null if the demo schools do not answer. */
export async function openWall(): Promise<{ wall: Wall; first: WallAnswer | null } | null> {
  try {
    const page = await askWall("");
    if (!page.ok) return null;
    const wall = (await page.json()) as Wall;
    const answer = await askWall(`/questions/${wall.questions[0]!.key}`);
    return { wall, first: answer.ok ? ((await answer.json()) as WallAnswer) : null };
  } catch {
    return null;
  }
}
