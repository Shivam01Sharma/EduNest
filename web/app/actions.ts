"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { HOME } from "@/lib/roles";
import { API_URL, SESSION, demoPassword } from "@/lib/server";
import type { Me, Role } from "@/lib/types";

const DEMO: Record<Role, string> = {
  teacher: "teacher1@neem-valley.example",
  parent: "parent1@neem-valley.example",
  admin: "admin@neem-valley.example",
};

/** Logs in to a demo account. The browser sends only the role; the password stays on the server. */
export async function enterDemo(_before: string | null, form: FormData): Promise<string | null> {
  const email = DEMO[form.get("role") as Role];
  if (!email) return "Choose one of the demo accounts.";
  let me: Me;
  try {
    const response = await fetch(`${API_URL}/api/auth/login`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ email, password: demoPassword() }),
      cache: "no-store",
    });
    const cookie = response.headers.getSetCookie().find((one) => one.startsWith(`${SESSION}=`));
    if (!response.ok || !cookie) throw new Error(`Login answered ${response.status}`);
    me = (await response.json()) as Me;
    (await cookies()).set(SESSION, cookie.slice(SESSION.length + 1).split(";")[0]!, {
      httpOnly: true,
      sameSite: "lax",
      secure: /;\s*secure/i.test(cookie),
      path: "/",
      maxAge: Number(cookie.match(/max-age=(\d+)/i)?.[1] ?? 0) || undefined,
    });
  } catch (error) {
    console.error("Demo login failed:", error instanceof Error ? error.message : "unknown");
    return "The demo school is not answering. Please try again in a minute.";
  }
  redirect(HOME[me.role]);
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
