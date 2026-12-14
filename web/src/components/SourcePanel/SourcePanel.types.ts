import type { Issue } from "@/api/contracts";
import type { SourceEditorProps } from "./SourceEditor/SourceEditor.types";

export type SourcePanelProps = SourceEditorProps & { issue?: Issue };
