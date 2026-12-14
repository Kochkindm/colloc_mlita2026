import type { Backend, VariableTypes } from "@/api/contracts";

export type Draft = {
  documentId: number;
  exampleId: string | null;
  source: string;
  backend: Backend;
  variableTypes: VariableTypes;
};

export type SourceDocument = Pick<
  Draft,
  "exampleId" | "source" | "variableTypes"
>;
