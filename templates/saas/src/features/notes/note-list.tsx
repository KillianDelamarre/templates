import { Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { removeNote } from "./actions";
import { getNotes } from "./queries";

export async function NoteList() {
  const notes = await getNotes();
  if (notes.length === 0) return <p className="text-muted-foreground">No notes yet.</p>;

  return (
    <ul className="divide-y rounded-lg border">
      {notes.map((note) => (
        <li key={note.id} className="flex items-center gap-3 px-4 py-2">
          <span className="min-w-0 flex-1 break-words">{note.text}</span>
          <form action={removeNote}>
            <input type="hidden" name="id" value={note.id} />
            <Button type="submit" variant="ghost" size="icon" aria-label={`Delete ${note.text}`}>
              <Trash2 />
            </Button>
          </form>
        </li>
      ))}
    </ul>
  );
}
