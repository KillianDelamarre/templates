import { Check } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { formatPrice, plans } from "@/config/plans";

export function PricingTable() {
  return (
    <div className="mx-auto grid max-w-3xl gap-6 sm:grid-cols-2">
      {Object.entries(plans).map(([id, plan]) => (
        <Card key={id}>
          <CardHeader>
            <CardTitle>{plan.name}</CardTitle>
            <CardDescription>{plan.description}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-1 flex-col gap-6">
            <p>
              <span className="text-3xl font-semibold">{formatPrice(plan.price?.monthly ?? 0)}</span>
              <span className="text-muted-foreground"> per month</span>
              {plan.price && (
                <span className="block text-sm text-muted-foreground">
                  or {formatPrice(plan.price.yearly)} per year
                </span>
              )}
            </p>
            <ul className="flex-1 space-y-2 text-sm">
              {plan.features.map((feature) => (
                <li key={feature} className="flex items-center gap-2">
                  <Check className="size-4" aria-hidden />
                  {feature}
                </li>
              ))}
            </ul>
            <Button asChild variant={plan.price ? "default" : "outline"}>
              <Link href="/sign-up">Get started</Link>
            </Button>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
