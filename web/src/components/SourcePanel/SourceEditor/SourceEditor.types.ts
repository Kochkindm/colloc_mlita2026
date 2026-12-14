import type { Ref } from "react";

export type EditorNavigation = { scrollToLine: (line: number) => void };

export type SourceEditorProps = {
  ref?: Ref<EditorNavigation>;
  source: string;
  focusedLine?: number;
  errorLines: readonly number[];
  readOnly: boolean;
  onChange: (source: string) => void;
};
