import type { Example } from "@/api/contracts";
import type { Draft } from "@/hooks/useDraft.types";

export type VerificationControlsProps = {
  examples: Example[];
  examplesUnavailable: boolean;
  draft: Draft;
  checking: boolean;
  reading: boolean;
  onExample: (id: string | null) => void;
  onOpen: (file: File | null) => Promise<void>;
  onVerify: () => void;
  onChange: (patch: Partial<Draft>) => void;
};
