import { useEffect, useState } from "react";
import { getExamples } from "@/api/client";
import type { Example, Issue } from "@/api/contracts";
import type { Draft, SourceDocument } from "./useDraft.types";

const emptyDraft: Draft = {
  documentId: 0,
  exampleId: null,
  source: "",
  backend: "both",
  variableTypes: {},
};

function fromExample(example: Example): SourceDocument {
  return {
    exampleId: example.id,
    source: example.source,
    variableTypes: example.variable_types,
  };
}

export function useDraft(
  reset: () => void,
  reportIssue: (issue: Issue) => void,
) {
  const [examples, setExamples] = useState<Example[]>([]);
  const [examplesUnavailable, setExamplesUnavailable] = useState(false);
  const [draft, setDraft] = useState(emptyDraft);
  const [reading, setReading] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    getExamples(controller.signal)
      .then((items) => {
        setExamples(items);
        const firstExample = items[0];
        if (!firstExample) return;
        setDraft((current) =>
          current === emptyDraft
            ? { ...current, ...fromExample(firstExample), documentId: 1 }
            : current,
        );
      })
      .catch(() => {
        if (!controller.signal.aborted) setExamplesUnavailable(true);
      });
    return () => controller.abort();
  }, []);

  function updateDraft(patch: Partial<Draft>) {
    setDraft((current) => ({ ...current, ...patch }));
    reset();
  }

  function selectExample(id: string | null) {
    const example = examples.find((item) => item.id === id);
    if (example) openDocument(fromExample(example));
  }

  function openDocument(document: SourceDocument) {
    setDraft((current) => ({
      ...current,
      ...document,
      documentId: current.documentId + 1,
    }));
    reset();
  }

  async function openFile(file: File | null) {
    if (!file) return;
    setReading(true);
    try {
      const source = new TextDecoder("utf-8", { fatal: true }).decode(
        await file.arrayBuffer(),
      );
      openDocument({ exampleId: null, source, variableTypes: {} });
    } catch {
      reportIssue({
        message: `Не удалось прочитать «${file.name}» как файл UTF-8.`,
      });
    } finally {
      setReading(false);
    }
  }

  return {
    examples,
    examplesUnavailable,
    draft,
    reading,
    updateDraft,
    selectExample,
    openFile,
  };
}
