import type { Role } from "./types";

export const HOME: Record<Role, string> = { teacher: "/early-bell", parent: "/ask", admin: "/ask" };

export const PAGES: Record<Role, { href: string; name: string }[]> = {
  teacher: [
    { href: "/early-bell", name: "Early Bell" },
    { href: "/ask", name: "Ask" },
  ],
  parent: [{ href: "/ask", name: "Ask" }],
  admin: [
    { href: "/ask", name: "Ask" },
    { href: "/early-bell", name: "Early Bell" },
  ],
};
