/** Call the Wall from the browser. A problem comes back as words that can be shown. */
export async function callWall<T>(route: string, method = "GET"): Promise<{ data?: T; problem?: string }> {
  try {
    const response = await fetch(`/api/wall/${route}`, { method });
    const body = await response.json();
    if (response.ok) return { data: body as T };
    const words = typeof body.detail === "string" ? body.detail : "The demo schools could not answer";
    return { problem: words };
  } catch {
    return { problem: "No connection to the demo schools. Please try again." };
  }
}
