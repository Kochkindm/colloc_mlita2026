import type { SolverResult } from "@/api/contracts";

export type SolverDetailsProps = {
  label: string;
  result: SolverResult;
  isLoop: boolean;
};
