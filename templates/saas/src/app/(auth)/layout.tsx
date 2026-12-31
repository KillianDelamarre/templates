import Link from "next/link";
import { Suspense } from "react";
import { site } from "@/config/site";
import { RedirectIfSignedIn } from "@/features/auth/redirect-if-signed-in";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <main className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center gap-6 px-4 py-12">
      <Suspense>
        <RedirectIfSignedIn />
      </Suspense>
      <Link href="/" className="text-center font-semibold">
        {site.name}
      </Link>
      {children}
    </main>
  );
}
