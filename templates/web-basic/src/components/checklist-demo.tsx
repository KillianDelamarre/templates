import { useState } from 'react'
import { Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { useLocalStorage } from '@/hooks/use-local-storage'

type Item = { id: string; text: string; done: boolean }

/** Example feature: a form, a list and saved state. Replace with your own. */
export function ChecklistDemo() {
  const [items, setItems] = useLocalStorage<Item[]>('checklist', [])
  const [text, setText] = useState('')

  function add(event: React.FormEvent) {
    event.preventDefault()
    const trimmed = text.trim()
    if (!trimmed) return
    setItems([...items, { id: crypto.randomUUID(), text: trimmed, done: false }])
    setText('')
  }

  const toggle = (id: string) =>
    setItems(items.map((item) => (item.id === id ? { ...item, done: !item.done } : item)))

  return (
    <Card>
      <CardHeader>
        <CardTitle>Checklist</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <form onSubmit={add} className="flex gap-2">
          <Input
            aria-label="New item"
            placeholder="Add something"
            value={text}
            onChange={(event) => setText(event.target.value)}
          />
          <Button type="submit">Add</Button>
        </form>
        {items.length === 0 && <p className="text-sm text-muted-foreground">Nothing here yet.</p>}
        <ul className="space-y-1">
          {items.map((item) => (
            <li key={item.id} className="flex items-center gap-3">
              <label className="flex flex-1 items-center gap-3">
                <input type="checkbox" checked={item.done} onChange={() => toggle(item.id)} />
                <span className={item.done ? 'text-muted-foreground line-through' : ''}>
                  {item.text}
                </span>
              </label>
              <Button
                variant="ghost"
                size="icon"
                aria-label={`Delete ${item.text}`}
                onClick={() => setItems(items.filter((other) => other.id !== item.id))}
              >
                <Trash2 />
              </Button>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  )
}
