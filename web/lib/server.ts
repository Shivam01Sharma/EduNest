import "server-only";

import { readFileSync } from "node:fs";
import path from "node:path";
import { cookies } from "next/headers";
import { notFound, redirect } from "next/navigation";
import { cache } from "react";
import type { Me, Role, School } from "./types";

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
  if (!token) redirect("/?ended=1#sign-in");
  const response = await fetch(`${API_URL}/api${route}`, {
    headers: { cookie: `${SESSION}=${token}` },
    cache: "no-store",
  });
  if (response.status === 401) redirect("/?ended=1#sign-in");
  if (!response.ok) throw new ApiError(response.status);
  return response.json() as Promise<T>;
}

export const getMe = cache(() => get<Me>("/auth/me"));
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
