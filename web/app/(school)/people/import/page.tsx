import type { Metadata } from "next";
import Link from "next/link";
import { ImportDesk } from "@/components/import-desk";
import { Page } from "@/components/page";
import { className } from "@/lib/school";
import { get, getSchool, only } from "@/lib/server";
import type { ClassRow } from "@/lib/types";

export const metadata: Metadata = { title: "Add many people" };

export default async function Import({ searchParams }: PageProps<"/people/import">) {
  await only("admin");
  const [school, classes, { kind }] = await Promise.all([getSchool(), get<ClassRow[]>("/classes"), searchParams]);
  return (
    <Page
      title="Add many people"
      top={<Link href="/people" className="link">Back to People</Link>}
      intro="Put a CSV file here and look at every line first. Either all people in the file are added, or nobody."
    >
      <ImportDesk school={school.name} first={kind === "teacher" || kind === "parent" ? kind : "student"} classes={classes.map(className)} />
    </Page>
  );
}
