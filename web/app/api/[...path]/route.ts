import { cookies } from "next/headers";
import type { NextRequest } from "next/server";
import { API_URL, SESSION } from "@/lib/server";

/** What the browser itself may call. Everything else is read by the server or not at all. */
const OPEN = [/^assistant$/, /^notices\/\d+$/];

async function pass(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  const path = (await params).path.join("/");
  if (!OPEN.some((route) => route.test(path))) return Response.json({ detail: "Not found" }, { status: 404 });
  if (request.method !== "GET") {
    const origin = request.headers.get("origin");
    if (!origin || URL.parse(origin)?.host !== request.headers.get("host")) {
      return Response.json({ detail: "Wrong origin" }, { status: 403 });
    }
  }
  const token = (await cookies()).get(SESSION)?.value;
  if (!token) return Response.json({ detail: "Please log in" }, { status: 401 });
  try {
    const answer = await fetch(`${API_URL}/api/${path}`, {
      method: request.method,
      headers: { cookie: `${SESSION}=${token}`, "content-type": "application/json" },
      body: request.method === "GET" ? undefined : await request.text(),
      cache: "no-store",
      signal: request.signal,
    });
    return new Response(answer.body, {
      status: answer.status,
      headers: {
        "content-type": answer.headers.get("content-type") ?? "application/json",
        "cache-control": "no-store, no-transform", // a compressed stream would arrive in one piece
      },
    });
  } catch {
    return Response.json({ detail: "The school server is not answering" }, { status: 502 });
  }
}

export { pass as GET, pass as POST };
