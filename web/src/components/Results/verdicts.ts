import type { Verdict } from "@/api/contracts";

export const verdicts = {
  Proved: { label: "Доказано", color: "teal" },
  Failed: { label: "Опровергнуто", color: "red" },
  Unknown: { label: "Неизвестно", color: "gray" },
  Conflict: { label: "Конфликт", color: "grape" },
} satisfies Record<Verdict, { label: string; color: string }>;

export const solvers = [
  { key: "z3", label: "Z3" },
  { key: "sat", label: "SAT" },
] as const;
