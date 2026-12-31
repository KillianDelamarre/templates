"use client";

import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { Field } from "@/components/field";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { authClient } from "@/lib/auth-client";

export function ProfileForm({ name }: { name: string }) {
  const router = useRouter();

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const newName = String(new FormData(event.currentTarget).get("name"));
    const { error } = await authClient.updateUser({ name: newName });
    if (error) {
      toast.error(error.message ?? "Could not save your profile.");
      return;
    }
    toast.success("Profile saved");
    router.refresh();
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Profile</CardTitle>
      </CardHeader>
      <CardContent>
        <form method="post" onSubmit={submit} className="space-y-4">
          <Field label="Name" name="name" defaultValue={name} autoComplete="name" required />
          <Button type="submit">Save</Button>
        </form>
      </CardContent>
    </Card>
  );
}
