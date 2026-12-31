import Link from "next/link";
import { Suspense } from "react";
import { ThemeToggle } from "@/components/theme-toggle";
import { Skeleton } from "@/components/ui/skeleton";
import { site } from "@/config/site";
import { UserMenu } from "@/features/auth/user-menu";
import { requireUser } from "@/lib/session";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <header className="border-b">
        <div className="mx-auto flex min-h-14 max-w-5xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-2">
          <Link href="/dashboard" className="min-w-0 flex-1 truncate font-semibold sm:flex-none">
            {site.name}
          </Link>
          <nav className="order-last flex w-full gap-4 sm:order-none sm:w-auto sm:flex-1 text-sm text-muted-foreground">
            {site.appNav.map((item) => (
              <Link key={item.href} href={item.href} className="hover:text-foreground">
                {item.label}
              </Link>
            ))}
          </nav>
          <ThemeToggle />
          <Suspense fallback={<Skeleton className="h-8 w-24" />}>
            <CurrentUserMenu />
          </Suspense>
        </div>
      </header>
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-10">{children}</main>
    </>
  );
}

async function CurrentUserMenu() {
  const user = await requireUser();
  return <UserMenu name={user.name} email={user.email} />;
}
