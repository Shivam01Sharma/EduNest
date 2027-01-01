import type { Metadata } from "next";
import { NoticeBoard } from "@/components/notice-board";
import { Page, Tabs } from "@/components/page";
import { UploadNotice } from "@/components/upload-notice";
import { className, counted } from "@/lib/school";
import { get, only } from "@/lib/server";
import type { ClassRow, FullNotice, IndexStatus } from "@/lib/types";

export const metadata: Metadata = { title: "Notices" };

const FILTERS = { all: "For everyone", parents: "For parents", teachers: "For teachers" };

export default async function Notices({ searchParams }: PageProps<"/notices">) {
  const me = await only("admin", "parent");
  const admin = me.role === "admin";
  const [notices, classes, status, asked] = await Promise.all([
    get<FullNotice[]>("/notices"),
    get<ClassRow[]>("/classes"),
    admin ? get<IndexStatus[]>("/notices/index") : null,
    searchParams,
  ]);
  const places = Object.fromEntries(classes.map((one) => [one.id, className(one)]));
  if (!status) {
    return (
      <Page title="Notices" intro="What the school has told you, newest first. Open a line to read it.">
        <div className="mt-8 border-t border-ink">
          {notices.length ? (
            <NoticeBoard notices={notices} places={places} />
          ) : (
            <p className="py-10 text-soft">The school has not sent any notices yet.</p>
          )}
        </div>
      </Page>
    );
  }
  const index = Object.fromEntries(status.map((one) => [one.notice_id, one]));
  const usable = status.filter((one) => one.parts > 0 && one.replaced_by === null).length;
  const chosen = typeof asked.for === "string" && asked.for in FILTERS ? asked.for : null;
  const shown = notices.filter((notice) => !chosen || notice.audience === chosen);
  return (
    <Page
      title="Notices"
      intro={`${counted(notices.length, "notice")}. The assistant answers from ${usable} of them and leaves out those that a newer one replaces.`}
    >
      <UploadNotice
        classes={classes.map((one) => ({ id: one.id, name: className(one) }))}
        current={notices
          .filter((notice) => index[notice.id]?.replaced_by === null)
          .map(({ id, title, audience, class_id }) => ({ id, title, audience, class_id }))}
      />
      <Tabs
        label="Readers"
        tabs={[
          { href: "/notices", name: "All", chosen: !chosen },
          ...Object.entries(FILTERS).map(([key, name]) => ({
            href: `/notices?for=${key}`,
            name,
            chosen: key === chosen,
          })),
        ]}
      />
      {shown.length ? (
        <NoticeBoard notices={shown} places={places} index={index} />
      ) : (
        <p className="border-b border-rule py-10 text-soft">No notices here yet. Add the first one above.</p>
      )}
    </Page>
  );
}
