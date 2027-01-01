import type { NextRequest } from "next/server";
import { askWall, sameOrigin } from "@/lib/server";

type Props = { params: Promise<{ kind: string; key: string }> };

/** Only the name of a fixed question or attack goes through. A body or a query is dropped. */
async function pass(kind: string, { params }: Props, method: "GET" | "POST") {
  const given = await params;
  if (given.kind !== kind || !/^[a-z-]{1,30}$/.test(given.key)) {
    return Response.json({ detail: "Not found" }, { status: 404 });
  }
  try {
    const answer = await askWall(`/${kind}/${given.key}`, method);
    const headers = new Headers({ "content-type": "application/json", "cache-control": "no-store" });
    const wait = answer.headers.get("retry-after");
    if (wait) headers.set("retry-after", wait);
    return new Response(answer.body, { status: answer.status, headers });
  } catch {
    return Response.json({ detail: "The demo schools are not answering" }, { status: 502 });
  }
}

export const GET = (_request: NextRequest, props: Props) => pass("questions", props, "GET");

export async function POST(request: NextRequest, props: Props) {
  if (!sameOrigin(request)) return Response.json({ detail: "Wrong origin" }, { status: 403 });
  return pass("attacks", props, "POST");
}
