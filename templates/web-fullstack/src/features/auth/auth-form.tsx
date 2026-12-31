"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Field } from "@/components/field";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { authClient } from "@/lib/auth-client";

const copy = {
  "sign-in": {
    title: "Sign in",
    submit: "Sign in",
    prompt: "New here?",
    link: { href: "/sign-up", label: "Create an account" },
  },
  "sign-up": {
    title: "Create an account",
    submit: "Create account",
    prompt: "Already have an account?",
    link: { href: "/sign-in", label: "Sign in" },
  },
} as const;

export function AuthForm({ mode }: { mode: keyof typeof copy }) {
  const router = useRouter();
  const [error, setError] = useState<string>();
  const [pending, setPending] = useState(false);
  const text = copy[mode];

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email"));
    const password = String(form.get("password"));

    setPending(true);
    setError(undefined);
    const result =
      mode === "sign-up"
        ? await authClient.signUp.email({ name: String(form.get("name")), email, password })
        : await authClient.signIn.email({ email, password });

    if (result.error) {
      setError(result.error.message ?? "Something went wrong. Please try again.");
      setPending(false);
      return;
    }
    router.push("/dashboard");
    router.refresh();
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <h1>{text.title}</h1>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* method="post" keeps passwords out of the URL if JavaScript hasn't loaded yet. */}
        <form method="post" onSubmit={submit} className="space-y-4">
          {mode === "sign-up" && <Field label="Name" name="name" autoComplete="name" required />}
          <Field label="Email" name="email" type="email" autoComplete="email" required />
          <Field
            label="Password"
            name="password"
            type="password"
            minLength={mode === "sign-up" ? 8 : undefined}
            autoComplete={mode === "sign-up" ? "new-password" : "current-password"}
            required
          />
          {mode === "sign-in" && (
            <Link href="/forgot-password" className="block text-sm underline underline-offset-4">
              Forgot your password?
            </Link>
          )}
          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}
          <Button type="submit" className="w-full" disabled={pending}>
            {text.submit}
          </Button>
        </form>
        <p className="text-center text-sm text-muted-foreground">
          {text.prompt}{" "}
          <Link href={text.link.href} className="text-foreground underline underline-offset-4">
            {text.link.label}
          </Link>
        </p>
      </CardContent>
    </Card>
  );
}
