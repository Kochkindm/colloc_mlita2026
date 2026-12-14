import type { Issue, Verification } from "@/api/contracts";

export type Run =
  | { status: "idle" }
  | { status: "checking" }
  | { status: "error"; issue: Issue }
  | { status: "done"; result: Verification; selected: string | null };
