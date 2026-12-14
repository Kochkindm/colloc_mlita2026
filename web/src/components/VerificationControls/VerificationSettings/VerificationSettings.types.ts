import type { Draft } from "@/hooks/useDraft.types";

export type VerificationSettingsProps = {
  draft: Draft;
  disabled: boolean;
  onChange: (patch: Partial<Draft>) => void;
};
