"use server";

import { cookies, headers } from "next/headers";
import { redirect } from "next/navigation";
import { HOME } from "@/lib/roles";
import { API_URL, SESSION, demoPassword, visitor } from "@/lib/server";
import type { Me, Role } from "@/lib/types";

const DEMO: Record<Role, string> = {
  teacher: "teacher1@neem-valley.example",
  parent: "parent1@neem-valley.example",
  admin: "admin@neem-valley.example",
};

class TooMany extends Error {}

/** Opens a session. The API's cookie is passed on to the browser. Null means a wrong name or password. */
async function open(email: string, password: string): Promise<Me | null> {
  const response = await fetch(`${API_URL}/api/auth/login`, {
    method: "POST",
    headers: { "content-type": "application/json", ...visitor(await headers()) },
    body: JSON.stringify({ email, password }),
    cache: "no-store",
  });
  if (response.status === 401) return null;
  if (response.status === 429) throw new TooMany(((await response.json()) as { detail: string }).detail);
  const cookie = response.headers.getSetCookie().find((one) => one.startsWith(`${SESSION}=`));
  if (!response.ok || !cookie) throw new Error(`Login answered ${response.status}`);
  const me = (await response.json()) as Me;
  (await cookies()).set(SESSION, cookie.slice(SESSION.length + 1).split(";")[0]!, {
    httpOnly: true,
    sameSite: "lax",
    secure: /;\s*secure/i.test(cookie),
    path: "/",
    maxAge: Number(cookie.match(/max-age=(\d+)/i)?.[1] ?? 0) || undefined,
  });
  return me;
}

/** Logs in to a demo account. The browser sends only the role; the password stays on the server. */
export async function enterDemo(_before: string | null, form: FormData): Promise<string | null> {
  const email = DEMO[form.get("role") as Role];
  if (!email) return "Choose one of the demo accounts.";
  let me: Me | null;
  try {
    me = await open(email, demoPassword());
    if (!me) throw new Error("the demo password was refused");
  } catch (error) {
    console.error("Demo login failed:", error instanceof Error ? error.message : "unknown");
    return "The demo school is not answering. Please try again in a minute.";
  }
  redirect(HOME[me.role]);
}

export type LoginProblem = { given: string; email?: string; password?: string; form?: string };

/** Logs in with a login name or an email, and a password from the school. Nothing of the password is kept or sent back. */
export async function logIn(_before: LoginProblem | null, form: FormData): Promise<LoginProblem | null> {
  const given = String(form.get("email") ?? "").trim();
  const password = String(form.get("password") ?? "");
  const problem: LoginProblem = { given: given.slice(0, 254) };
  if (!/^(\S+@\S+|[a-z][a-z0-9]*-\d+)$/i.test(given)) {
    problem.email = given ? "Write a login name like neem-0142, or a complete email." : "Write your login name or email.";
  }
  if (!password) problem.password = "Write your password.";
  if (problem.email || problem.password) return problem;
  let me: Me | null;
  try {
    me = given.length > 254 || password.length > 200 ? null : await open(given, password);
  } catch (error) {
    if (error instanceof TooMany) return { ...problem, form: error.message };
    console.error("Login failed:", error instanceof Error ? error.message : "unknown");
    return { ...problem, form: "The school is not answering. Please try again in a minute." };
  }
  if (!me) return { ...problem, form: "Wrong login name or password. Check both, or ask the school office for help." };
  redirect(me.must_change_password ? "/new-password" : HOME[me.role]);
}

export async function signOut() {
  const jar = await cookies();
  const token = jar.get(SESSION)?.value;
  jar.delete(SESSION);
  if (token) {
    await fetch(`${API_URL}/api/auth/logout`, {
      method: "POST",
      headers: { cookie: `${SESSION}=${token}` },
    }).catch(() => console.error("The API did not confirm the logout"));
  }
  redirect("/");
}
