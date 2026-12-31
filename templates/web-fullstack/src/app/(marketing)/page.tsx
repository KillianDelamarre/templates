import Link from "next/link";
import { Button } from "@/components/ui/button";
import { site } from "@/config/site";

export default function HomePage() {
  return (
    <section className="mx-auto max-w-3xl space-y-6 px-4 py-24 text-center">
      <h1 className="text-4xl font-semibold tracking-tight text-balance sm:text-5xl">
        {site.description}
      </h1>
      <p className="text-lg text-muted-foreground">
        Replace this with one or two sentences on what {site.name} does for people.
      </p>
      <Button asChild size="lg">
        <Link href="/sign-up">Create an account</Link>
      </Button>
    </section>
  );
}
