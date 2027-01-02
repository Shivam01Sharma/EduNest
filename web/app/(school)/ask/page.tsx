import type { Metadata } from "next";
import { AskDesk } from "@/components/ask-desk";
import { ApiError, get, getMe } from "@/lib/server";
import type { ClassRow, SavedMessage, Student } from "@/lib/types";

export const metadata: Metadata = { title: "Ask" };

/** Questions this person can really ask, made from what they are allowed to see. */
async function suggestions(role: string): Promise<string[]> {
  if (role === "parent") {
    const child = (await get<Student[]>("/students"))[0]?.full_name;
    return [
      ...(child
        ? [
            `Is ${child}'s attendance enough for the annual exams?`,
            `How did ${child} do in the Mid-Term?`,
            `What is ${child}'s timetable on Monday?`,
          ]
        : []),
      "Winter break kab se kab tak hai?",
    ];
  }
  const first = (await get<ClassRow[]>("/classes"))[0];
  const place = first && `${first.grade}-${first.section}`;
  const shared = [
    ...(place ? [`How many students in ${place} are flagged for risk?`, `What is the timetable of ${place} on Monday?`] : []),
    "What attendance do students need for the annual exams?",
  ];
  return [...shared, role === "admin" ? "When is the next parent-teacher meeting?" : "Winter break kab se kab tak hai?"];
}

async function savedChat(id: number): Promise<SavedMessage[] | null> {
  try {
    return await get<SavedMessage[]>(`/chats/${id}`);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null; // deleted, or not theirs
    throw error;
  }
}

export default async function Ask({ searchParams }: PageProps<"/ask">) {
  const [me, { chat, q }] = await Promise.all([getMe(), searchParams]);
  const id = typeof chat === "string" && /^\d{1,9}$/.test(chat) ? Number(chat) : null;
  const [ideas, messages] = await Promise.all([suggestions(me.role), id === null ? null : savedChat(id)]);
  return (
    <AskDesk
      role={me.role}
      ideas={ideas}
      draft={typeof q === "string" ? q.slice(0, 500) : ""}
      chatId={messages ? id : null}
      saved={messages ?? []}
    />
  );
}
