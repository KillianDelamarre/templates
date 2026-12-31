/** Name, description and navigation. Start here when making a new app. */
export const site = {
  name: "My App",
  description: "Everything you need, in one place.",
  appNav: [
    { label: "Dashboard", href: "/dashboard" },
    { label: "Billing", href: "/billing" },
    { label: "Settings", href: "/settings" },
  ],
} as const;
