import type { Metadata } from "next";
import { Suspense } from "react";
import { Skeleton } from "@/components/ui/skeleton";
import { NoteForm } from "@/features/notes/note-form";
import { NoteList } from "@/features/notes/note-list";

export const metadata: Metadata = { title: "Dashboard" };

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
      <NoteForm />
      <Suspense fallback={<Skeleton className="h-24 w-full" />}>
        <NoteList />
      </Suspense>
    </div>
  );
}
