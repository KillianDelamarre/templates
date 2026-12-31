import "server-only";
import { and, count, desc, eq } from "drizzle-orm";
import { db } from "@/db";
import { notes } from "@/db/schema";
import { getPlan } from "@/features/billing/queries";
import { requireUser } from "@/lib/session";

// Every query looks up the user itself, so callers can't reach someone else's data.

export async function getNotes() {
  const user = await requireUser();
  return db.select().from(notes).where(eq(notes.userId, user.id)).orderBy(desc(notes.createdAt));
}

/** Returns false when the user has reached their plan's limit. */
export async function createNote(text: string) {
  const user = await requireUser();
  const plan = await getPlan();
  const [used] = await db.select({ count: count() }).from(notes).where(eq(notes.userId, user.id));
  if (used.count >= plan.limits.notes) return false;
  await db.insert(notes).values({ userId: user.id, text });
  return true;
}

export async function deleteNote(id: string) {
  const user = await requireUser();
  await db.delete(notes).where(and(eq(notes.id, id), eq(notes.userId, user.id)));
}
