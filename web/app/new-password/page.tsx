import type { Metadata } from "next";
import Link from "next/link";
import { PasswordForm } from "@/components/password-form";
import { Symbol } from "@/components/wordmark";
import { HOME } from "@/lib/roles";
import { get } from "@/lib/server";
import type { Me } from "@/lib/types";

export const metadata: Metadata = { title: "Your password" };

/** The first stop of a new ID, and the place to change a password later. */
export default async function NewPassword() {
  const me = await get<Me>("/auth/me");
  const first = me.must_change_password;
  return (
    <main id="main" data-login={me.role} className="grid min-h-dvh place-items-center bg-linear-to-b from-accent-wash to-paper px-5 py-10">
      <div className="w-full max-w-lg">
        <Symbol plays className="size-16" />
        <h1 className="mt-5 text-4xl sm:text-5xl">{first ? `Welcome, ${me.full_name.split(" ")[0]}` : "Change your password"}</h1>
        <p className="mt-3 text-lg leading-8">
          {first ? "Choose your own password. After that, nobody else knows it, and the starting password stops working." : "Other devices where you are logged in will be logged out."}
        </p>
        <p className="mt-4 font-mono text-sm text-soft">Login name: {me.login_name}</p>
        {me.is_fixed ? (
          <p className="sheet mt-6 p-5 leading-7">This is a one-click demo account that everyone shares, so its password cannot be changed.</p>
        ) : (
          <PasswordForm first={first} />
        )}
        {!first && <Link href={HOME[me.role]} className="link mt-6 inline-flex min-h-11 items-center">Back to the school</Link>}
      </div>
    </main>
  );
}
