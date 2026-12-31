"use client";

import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { authClient } from "@/lib/auth-client";

/** Opens Stripe's billing portal: cancel, change card, download invoices. */
export function ManageBillingButton() {
  const [pending, setPending] = useState(false);

  async function open() {
    setPending(true);
    const { error } = await authClient.subscription.billingPortal({ returnUrl: "/billing" });
    if (error) {
      toast.error("Could not open billing. Please try again.");
      setPending(false);
    }
  }

  return (
    <Button disabled={pending} onClick={open}>
      Manage billing
    </Button>
  );
}
