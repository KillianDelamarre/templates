import "server-only";
import { and, desc, eq } from "drizzle-orm";
import { db } from "@/db";
import { notes } from "@/db/schema";
import { requireUser } from "@/lib/session";

// Every query looks up the user itself, so callers can't reach someone else's data.

export async function getNotes() {
  const user = await requireUser();
  return db.select().from(notes).where(eq(notes.userId, user.id)).orderBy(desc(notes.createdAt));
}

export async function createNote(text: string) {
  const user = await requireUser();
  await db.insert(notes).values({ userId: user.id, text });
}

export async function deleteNote(id: string) {
  const user = await requireUser();
  await db.delete(notes).where(and(eq(notes.id, id), eq(notes.userId, user.id)));
}
