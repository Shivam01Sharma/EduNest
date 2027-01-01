import { PublicFooter, PublicHeader } from "@/components/public";

export default function PublicLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="mx-auto max-w-[90rem]">
      <PublicHeader />
      {children}
      <PublicFooter />
    </div>
  );
}
