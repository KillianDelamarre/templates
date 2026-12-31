"use client";

import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { formatPrice, type Interval } from "@/config/plans";
import { authClient } from "@/lib/auth-client";

export function UpgradeButtons({
  plan,
  price,
}: {
  plan: string;
  price: { monthly: number; yearly: number };
}) {
  const [pending, setPending] = useState(false);

  async function upgrade(interval: Interval) {
    setPending(true);
    // On success this sends the browser to Stripe Checkout.
    const { error } = await authClient.subscription.upgrade({
      plan,
      annual: interval === "yearly",
      successUrl: "/billing",
      cancelUrl: "/billing",
      returnUrl: "/billing",
    });
    if (error) {
      toast.error("Could not start checkout. Please try again.");
      setPending(false);
    }
  }

  return (
    <div className="flex flex-wrap gap-2">
      <Button disabled={pending} onClick={() => upgrade("monthly")}>
        {formatPrice(price.monthly)} per month
      </Button>
      <Button disabled={pending} variant="outline" onClick={() => upgrade("yearly")}>
        {formatPrice(price.yearly)} per year
      </Button>
    </div>
  );
}
