import type { Metadata } from "next";
import Link from "next/link";
import { Page } from "@/components/page";
import { SettingsForm } from "@/components/settings-form";
import { LogoForm } from "@/components/logo-form";
import { get, getSchool, only } from "@/lib/server";
import type { Settings } from "@/lib/types";

export const metadata: Metadata = { title: "Settings" };

export default async function SettingsPage() {
  await only("admin");
  const [school, settings] = await Promise.all([getSchool(), get<Settings>("/school/settings")]);
  return (
    <Page title="Settings" intro={<>The logo, the school year and the times of the day at {school.name}. New here? <Link href="/setup" className="link">Follow the setup guide</Link></>}>
      <div className="grid items-start gap-8 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <SettingsForm settings={settings} />
        <LogoForm school={school.name} version={settings.logo_version} />
      </div>
    </Page>
  );
}
