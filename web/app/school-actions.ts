"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";
import { HOME } from "@/lib/roles";
import { change, get } from "@/lib/server";
import type { Done, IdSlip, ImportResult, Me, Period, PersonKind, Substitution } from "@/lib/types";

/*
 * Everything an admin changes. Each action has one fixed address, and the API checks the role, the
 * school and every value again. A change that worked also brings the fresh page with it.
 */

const id = (value: number) => {
  if (!Number.isInteger(value)) throw new Error("Not a number");
  return value;
};

async function saved<T>(answer: Promise<Done<T>>): Promise<Done<T>> {
  const done = await answer;
  if (done.problem === undefined) refresh();
  return done;
}

// People

export type NewPerson = {
  kind: PersonKind;
  full_name: string;
  email?: string;
  level?: string | null;
  class_id?: number | null;
  roll_no?: number | null;
  admission_no?: string;
  child_ids?: number[];
};

export const addPerson = async (person: NewPerson) => saved(change<IdSlip>("POST", "/people", person));

export const importPeople = async (kind: string, text: string, save: boolean) =>
  change<ImportResult>("POST", "/people/import", { kind, text, save });

export const changeUser = async (user: number, body: { full_name: string; email: string; level: string | null }) =>
  saved(change("PATCH", `/users/${id(user)}`, body));

export const changeStudent = async (
  student: number,
  body: { full_name: string; class_id: number; roll_no: number | null; admission_no: string },
) => saved(change("PATCH", `/students/${id(student)}`, body));

export const switchPerson = async (kind: "users" | "students", person: number, is_active: boolean) =>
  saved(change("PUT", `/${kind === "users" ? "users" : "students"}/${id(person)}/active`, { is_active }));

export const resetPassword = async (user: number) => saved(change<IdSlip>("POST", `/users/${id(user)}/password`));

export const setChildren = async (user: number, student_ids: number[]) =>
  saved(change("PUT", `/users/${id(user)}/children`, { student_ids }));

// Classes, subjects and departments

export const saveClass = async (place: number | null, body: { grade: number; section: string; class_teacher_id: number | null }) =>
  saved(place === null ? change("POST", "/classes", body) : change("PATCH", `/classes/${id(place)}`, body));

export const saveSubject = async (subject: number | null, body: { code: string; name: string; department_id: number | null }) =>
  saved(subject === null ? change("POST", "/subjects", body) : change("PATCH", `/subjects/${id(subject)}`, body));

export const saveDepartment = async (department: number | null, body: { name: string; head_id: number | null }) =>
  saved(department === null ? change("POST", "/departments", body) : change("PATCH", `/departments/${id(department)}`, body));

export const setTeacher = async (place: number, subject: number, teacher_id: number | null) =>
  saved(change("PUT", `/classes/${id(place)}/subjects/${id(subject)}`, { teacher_id }));

// Timetable

export const placeLesson = async (place: number, weekday: number, period: number, subject_id: number, teacher_id: number) =>
  saved(change("PUT", `/classes/${id(place)}/timetable/${id(weekday)}/${id(period)}`, { subject_id, teacher_id }));

export const removeLesson = async (place: number, weekday: number, period: number) =>
  saved(change("DELETE", `/classes/${id(place)}/timetable/${id(weekday)}/${id(period)}`));

export const addSubstitute = async (body: { day: string; class_id: number; period: number; substitute_id: number }) =>
  saved(change<Substitution>("POST", "/substitutions", body));

export const removeSubstitute = async (substitution: number) => saved(change("DELETE", `/substitutions/${id(substitution)}`));

// Settings

export const saveSettings = async (body: { academic_year: string; week_days: number; periods: Period[] }) =>
  saved(change("PUT", "/school/settings", body));

export type PasswordProblem = { current?: string; next?: string; again?: string; form?: string };

/** Chooses an own password. Nothing of it is kept or sent back. */
export async function choosePassword(_before: PasswordProblem | null, form: FormData): Promise<PasswordProblem | null> {
  const [current, next, again] = ["current", "next", "again"].map((name) => String(form.get(name) ?? ""));
  const problem: PasswordProblem = {};
  if (!current) problem.current = "Write your present password.";
  if (next!.length < 10) problem.next = "Use at least 10 characters.";
  else if (next!.length > 200) problem.next = "Use at most 200 characters.";
  if (next !== again) problem.again = "The two new passwords are not the same.";
  if (Object.keys(problem).length) return problem;
  const done = await change("POST", "/auth/password", { current, new: next });
  if (done.problem !== undefined) return { form: done.problem };
  redirect(HOME[(await get<Me>("/auth/me")).role]);
}
