import { ChecklistDemo } from '@/components/checklist-demo'
import { site } from '@/config/site'

export function HomePage() {
  return (
    <div className="space-y-8">
      <div className="space-y-2">
        <h1 className="text-3xl font-semibold tracking-tight">{site.name}</h1>
        <p className="text-muted-foreground">{site.description}</p>
      </div>
      <ChecklistDemo />
    </div>
  )
}
