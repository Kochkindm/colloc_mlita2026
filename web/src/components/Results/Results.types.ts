import type { Run } from "@/hooks/useVerification.types";

export type ResultsProps = {
  run: Run;
  onSelect: (id: string | null) => void;
  onJump: (line: number) => void;
};
