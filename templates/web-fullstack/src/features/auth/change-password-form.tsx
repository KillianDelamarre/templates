"use client";

import { toast } from "sonner";
import { Field } from "@/components/field";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { authClient } from "@/lib/auth-client";

export function ChangePasswordForm() {
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const { error } = await authClient.changePassword({
      currentPassword: String(data.get("old-password")),
      newPassword: String(data.get("new-password")),
      revokeOtherSessions: true,
    });
    if (error) {
      toast.error(error.message ?? "Could not change your password.");
      return;
    }
    toast.success("Password changed");
    form.reset();
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Password</CardTitle>
        <CardDescription>Changing it signs you out on every other device.</CardDescription>
      </CardHeader>
      <CardContent>
        <form method="post" onSubmit={submit} className="space-y-4">
          <Field
            label="Current password"
            name="old-password"
            type="password"
            autoComplete="current-password"
            required
          />
          <Field
            label="New password"
            name="new-password"
            type="password"
            minLength={8}
            autoComplete="new-password"
            required
          />
          <Button type="submit">Change password</Button>
        </form>
      </CardContent>
    </Card>
  );
}
