import type { Metadata } from "next";
import { Suspense } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { paidPlanIds, plans } from "@/config/plans";
import { ManageBillingButton } from "@/features/billing/manage-billing-button";
import { getPlan } from "@/features/billing/queries";
import { UpgradeButtons } from "@/features/billing/upgrade-buttons";

export const metadata: Metadata = { title: "Billing" };

export default function BillingPage() {
  return (
    <div className="max-w-xl space-y-6">
      <h1 className="text-2xl font-semibold tracking-tight">Billing</h1>
      <Suspense fallback={<Skeleton className="h-40 w-full" />}>
        <CurrentPlan />
      </Suspense>
    </div>
  );
}

async function CurrentPlan() {
  const current = await getPlan();
  return (
    <>
      <Card>
        <CardHeader>
          <CardTitle>Current plan: {current.name}</CardTitle>
          <CardDescription>
            {current.status === "past_due"
              ? "Your last payment failed. Update your card to keep your plan."
              : current.endsAt
                ? `Ends on ${current.endsAt.toLocaleDateString("en-US", { dateStyle: "long" })}.`
                : current.description}
          </CardDescription>
        </CardHeader>
        {current.id !== "free" && (
          <CardContent>
            <ManageBillingButton />
          </CardContent>
        )}
      </Card>
      {current.id === "free" &&
        paidPlanIds.map((id) => {
          const plan = plans[id];
          if (!plan.price) return null;
          return (
            <Card key={id}>
              <CardHeader>
                <CardTitle>Upgrade to {plan.name}</CardTitle>
                <CardDescription>{plan.features.join(", ")}</CardDescription>
              </CardHeader>
              <CardContent>
                <UpgradeButtons plan={id} price={plan.price} />
              </CardContent>
            </Card>
          );
        })}
    </>
  );
}
