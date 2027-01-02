import { PublicFooter, PublicHeader } from "@/components/public";

export default function PublicLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <PublicHeader />
      <div className="mx-auto max-w-[90rem]">{children}</div>
      <PublicFooter />
    </>
  );
}
