import { site } from '@/config/site'

export function AboutPage() {
  return (
    <div className="space-y-2">
      <h1 className="text-3xl font-semibold tracking-tight">About</h1>
      <p className="text-muted-foreground">Say what {site.name} does and who it is for.</p>
    </div>
  )
}
