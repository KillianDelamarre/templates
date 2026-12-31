"use client";

import { toast } from "sonner";
import { Field } from "@/components/field";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { authClient } from "@/lib/auth-client";
import { hardRedirect } from "@/lib/hard-redirect";

export function DeleteAccountForm() {
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const password = String(new FormData(event.currentTarget).get("current-password"));
    const { error } = await authClient.deleteUser({ password });
    if (error) {
      toast.error(error.message ?? "Could not delete your account.");
      return;
    }
    hardRedirect("/");
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Delete account</CardTitle>
        <CardDescription>This permanently deletes your account and all its data.</CardDescription>
      </CardHeader>
      <CardContent>
        <form method="post" onSubmit={submit} className="space-y-4">
          <Field
            label="Confirm your password"
            name="current-password"
            type="password"
            autoComplete="current-password"
            required
          />
          <Button type="submit" variant="destructive">
            Delete account
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
