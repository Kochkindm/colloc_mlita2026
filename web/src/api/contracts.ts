export type Backend = "both" | "z3" | "sat";
export type VariableType = "int" | "real" | "rat" | "bool" | "poly";
export type VariableTypes = Record<string, VariableType>;
export type Verdict = "Proved" | "Failed" | "Unknown" | "Conflict";

export type SolverResult =
  | { verdict: "Proved" }
  | { verdict: "Failed"; model: Record<string, string> }
  | { verdict: "Unknown"; reason: string };

export type Check = {
  id: string;
  description: string;
  formula: string;
  line: number | null;
  verdict: Verdict;
  z3: SolverResult | null;
  sat: SolverResult | null;
};

export type Verification = {
  program: string;
  verdict: Verdict;
  failed_source_lines: number[];
  checks: Check[];
};

export type Example = {
  id: string;
  label: string;
  source: string;
  variable_types: VariableTypes;
};

export type VerifyRequest = {
  source: string;
  backend: Backend;
  variable_types: VariableTypes;
};

export type Issue = {
  message: string;
  line?: number | null;
  column?: number | null;
};

export type ApiFailure = {
  detail?: Issue | { msg: string }[];
};
