import { useState } from "react";
import { ApiError, verify } from "@/api/client";
import type { Issue } from "@/api/contracts";
import type { Draft } from "./useDraft.types";
import type { Run } from "./useVerification.types";

export function useVerification() {
  const [run, setRun] = useState<Run>({ status: "idle" });

  async function check({ source, backend, variableTypes }: Draft) {
    setRun({ status: "checking" });
    try {
      const result = await verify({
        source,
        backend,
        variable_types: variableTypes,
      });
      const firstMatchingCheck = result.checks.find(
        ({ verdict }) => verdict !== "Proved" && verdict === result.verdict,
      );
      setRun({
        status: "done",
        result,
        selected: firstMatchingCheck?.id ?? null,
      });
    } catch (error) {
      reportIssue(
        error instanceof ApiError
          ? error.issue
          : { message: "Не удалось получить результат от сервера." },
      );
    }
  }

  function reportIssue(issue: Issue) {
    setRun({ status: "error", issue });
  }

  function selectCheck(selected: string | null) {
    setRun((current) =>
      current.status === "done" ? { ...current, selected } : current,
    );
  }

  function reset() {
    setRun({ status: "idle" });
  }

  return { run, check, reportIssue, reset, selectCheck };
}
