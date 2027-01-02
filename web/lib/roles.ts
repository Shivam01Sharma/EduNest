import type { Role } from "./types";

/** Every login the product has. Each has its own colour in globals.css, chosen by `data-login`. */
export type Login = Role | "student" | "super_admin";

export const LOGINS: Record<Login, string> = {
  teacher: "Teacher",
  parent: "Parent",
  admin: "School admin",
  student: "Student",
  super_admin: "Super admin",
};

/** The demo accounts of the logins that work today. A new one also needs its account in `enterDemo`. */
export const DOORS: { login: Role; name: string; person: string; sees: string }[] = [
  { login: "teacher", name: LOGINS.teacher, person: "Classes 9‑A and 9‑B", sees: "The Early Bell list of students to check on, and the assistant." },
  { login: "parent", name: LOGINS.parent, person: "Two children, 9‑A and 10‑B", sees: "Attendance, results, timetable and notices for both children." },
  { login: "admin", name: LOGINS.admin, person: "The whole school", sees: "People, classes, the timetable, notices and Early Bell for every class." },
];

export const HOME: Record<Role, string> = { teacher: "/early-bell", parent: "/children", admin: "/overview" };

export const PAGES: Record<Role, { href: string; name: string }[]> = {
  teacher: [
    { href: "/early-bell", name: "Early Bell" },
    { href: "/classes", name: "Classes" },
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
    { href: "/timetable", name: "Timetable" },
    { href: "/notices", name: "Notices" },
    { href: "/ask", name: "Ask" },
    { href: "/early-bell", name: "Early Bell" },
    { href: "/history", name: "History" },
    { href: "/settings", name: "Settings" },
  ],
};

/** Level of a teacher login, in words. Heads and class teachers come from departments and classes. */
export const LEVELS = { principal: "Principal", vice_principal: "Vice principal" } as const;
