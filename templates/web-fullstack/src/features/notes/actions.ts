"use server";

import { refresh } from "next/cache";
import { z } from "zod";
import * as queries from "./queries";

const noteText = z.string().trim().min(1, "Write something first.").max(500, "Keep it under 500 characters.");

export type NoteFormState = { error?: string; text?: string };

export async function addNote(_previous: NoteFormState, form: FormData): Promise<NoteFormState> {
  const text = String(form.get("text") ?? "");
  const parsed = noteText.safeParse(text);
  if (!parsed.success) return { error: parsed.error.issues[0].message, text };

  await queries.createNote(parsed.data);
  refresh();
  return {};
}

export async function removeNote(form: FormData) {
  const id = z.uuid().parse(form.get("id"));
  await queries.deleteNote(id);
  refresh();
}
