import type { Metadata } from "next";
import { Suspense } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { ChangePasswordForm } from "@/features/auth/change-password-form";
import { DeleteAccountForm } from "@/features/auth/delete-account-form";
import { ProfileForm } from "@/features/auth/profile-form";
import { requireUser } from "@/lib/session";

export const metadata: Metadata = { title: "Settings" };

export default function SettingsPage() {
  return (
    <div className="max-w-xl space-y-6">
      <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
      <Suspense fallback={<Skeleton className="h-40 w-full" />}>
        <Profile />
      </Suspense>
      <ChangePasswordForm />
      <DeleteAccountForm />
    </div>
  );
}

async function Profile() {
  const user = await requireUser();
  return <ProfileForm name={user.name} />;
}
