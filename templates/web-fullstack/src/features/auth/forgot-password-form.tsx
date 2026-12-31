"use client";

import { useState } from "react";
import { Field } from "@/components/field";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { authClient } from "@/lib/auth-client";

export function ForgotPasswordForm() {
  const [status, setStatus] = useState<"idle" | "pending" | "sent" | "error">("idle");

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const email = String(new FormData(event.currentTarget).get("email"));
    setStatus("pending");
    const { error } = await authClient.requestPasswordReset({ email, redirectTo: "/reset-password" });
    setStatus(error ? "error" : "sent");
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <h1>Forgot your password?</h1>
        </CardTitle>
      </CardHeader>
      <CardContent>
        {status === "sent" ? (
          <p role="status">If that email has an account, a reset link is on its way.</p>
        ) : (
          <form method="post" onSubmit={submit} className="space-y-4">
            <Field label="Email" name="email" type="email" autoComplete="email" required />
            {status === "error" && (
              <p role="alert" className="text-sm text-destructive">
                Something went wrong. Please try again.
              </p>
            )}
            <Button type="submit" className="w-full" disabled={status === "pending"}>
              Send reset link
            </Button>
          </form>
        )}
      </CardContent>
    </Card>
  );
}
