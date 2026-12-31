"use client";

import { useActionState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { addNote } from "./actions";

export function NoteForm() {
  const [state, action, pending] = useActionState(addNote, {});
  return (
    <form action={action} className="space-y-2">
      <div className="flex gap-2">
        <Input name="text" aria-label="New note" placeholder="Write a note" defaultValue={state.text} />
        <Button type="submit" disabled={pending}>
          Add
        </Button>
      </div>
      {state.error && (
        <p role="alert" className="text-sm text-destructive">
          {state.error}
        </p>
      )}
    </form>
  );
}
