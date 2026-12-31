import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ResetPasswordForm } from "@/features/auth/reset-password-form";

export const metadata: Metadata = { title: "Reset password" };

type Props = PageProps<"/reset-password">;

export default function ResetPasswordPage({ searchParams }: Props) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <h1>Choose a new password</h1>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <Suspense fallback={<Skeleton className="h-24 w-full" />}>
          <ResetForm searchParams={searchParams} />
        </Suspense>
      </CardContent>
    </Card>
  );
}

async function ResetForm({ searchParams }: Pick<Props, "searchParams">) {
  const { token } = await searchParams;
  if (typeof token === "string") return <ResetPasswordForm token={token} />;
  return (
    <p>
      This link is invalid or has expired.{" "}
      <Link href="/forgot-password" className="underline underline-offset-4">
        Get a new one
      </Link>
    </p>
  );
}
