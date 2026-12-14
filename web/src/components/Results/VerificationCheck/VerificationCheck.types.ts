import type { Check } from "@/api/contracts";

export type VerificationCheckProps = {
  check: Check;
  onJump: (line: number) => void;
};
