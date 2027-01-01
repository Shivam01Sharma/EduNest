import type { Role } from "./types";

export const HOME: Record<Role, string> = { teacher: "/early-bell", parent: "/children", admin: "/overview" };

export const PAGES: Record<Role, { href: string; name: string }[]> = {
  teacher: [
    { href: "/early-bell", name: "Early Bell" },
    { href: "/ask", name: "Ask" },
  ],
  parent: [
    { href: "/children", name: "Children" },
    { href: "/notices", name: "Notices" },
    { href: "/ask", name: "Ask" },
  ],
  admin: [
    { href: "/overview", name: "Overview" },
    { href: "/people", name: "People" },
    { href: "/classes", name: "Classes" },
    { href: "/notices", name: "Notices" },
    { href: "/ask", name: "Ask" },
    { href: "/early-bell", name: "Early Bell" },
  ],
};
