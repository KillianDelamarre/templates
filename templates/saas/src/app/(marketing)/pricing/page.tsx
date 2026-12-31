import type { Metadata } from "next";
import { PricingTable } from "@/features/marketing/pricing-table";

export const metadata: Metadata = { title: "Pricing" };

export default function PricingPage() {
  return (
    <section className="space-y-10 px-4 py-20">
      <h1 className="text-center text-4xl font-semibold tracking-tight">Pricing</h1>
      <PricingTable />
    </section>
  );
}
