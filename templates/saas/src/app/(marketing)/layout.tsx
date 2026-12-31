import Link from "next/link";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { site } from "@/config/site";

export default function MarketingLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <header className="border-b">
        <div className="mx-auto flex h-14 max-w-5xl items-center gap-2 px-4">
          <Link href="/" className="min-w-0 flex-1 truncate font-semibold">
            {site.name}
          </Link>
          <Button asChild variant="ghost">
            <Link href="/pricing">Pricing</Link>
          </Button>
          <ThemeToggle />
          <Button asChild variant="ghost">
            <Link href="/sign-in">Sign in</Link>
          </Button>
          <Button asChild className="hidden sm:inline-flex">
            <Link href="/sign-up">Get started</Link>
          </Button>
        </div>
      </header>
      <main className="flex-1">{children}</main>
    </>
  );
}
