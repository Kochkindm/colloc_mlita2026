import { python } from "@codemirror/lang-python";
import { Decoration, EditorView } from "@codemirror/view";
import CodeMirror from "@uiw/react-codemirror";
import {
  useCallback,
  useEffect,
  useImperativeHandle,
  useMemo,
  useState,
} from "react";
import type { SourceEditorProps } from "./SourceEditor.types";

const editorExtensions = [
  python(),
  EditorView.contentAttributes.of({ "aria-label": "Исходный код Python" }),
  EditorView.theme({
    "&": { fontSize: "var(--mantine-font-size-sm)" },
    ".cm-verification-line": {
      backgroundColor: "var(--mantine-color-red-light)",
    },
    ".cm-related-line": {
      backgroundColor: "var(--mantine-color-blue-light)",
    },
  }),
];
const errorHighlight = Decoration.line({ class: "cm-verification-line" });
const relatedHighlight = Decoration.line({ class: "cm-related-line" });

export default function SourceEditor({
  ref,
  source,
  focusedLine,
  errorLines,
  readOnly,
  onChange,
}: SourceEditorProps) {
  const [view, setView] = useState<EditorView>();
  const extensions = useMemo(
    () => [
      ...editorExtensions,
      EditorView.decorations.compute(["doc"], ({ doc }) => {
        const highlights = new Map(
          errorLines.map((line) => [line, errorHighlight]),
        );
        if (focusedLine != null && !highlights.has(focusedLine)) {
          highlights.set(focusedLine, relatedHighlight);
        }
        const ranges = [];
        for (const [line, highlight] of highlights) {
          if (line > 0 && line <= doc.lines) {
            ranges.push(highlight.range(doc.line(line).from));
          }
        }
        return Decoration.set(ranges, true);
      }),
    ],
    [errorLines, focusedLine],
  );

  const scrollToLine = useCallback(
    (line: number) => {
      if (view && line > 0 && line <= view.state.doc.lines) {
        view.dispatch({
          effects: EditorView.scrollIntoView(view.state.doc.line(line).from, {
            y: "center",
          }),
        });
      }
    },
    [view],
  );

  useImperativeHandle(ref, () => ({ scrollToLine }), [scrollToLine]);
  useEffect(() => {
    if (focusedLine != null) scrollToLine(focusedLine);
  }, [focusedLine, scrollToLine]);

  return (
    <CodeMirror
      onCreateEditor={setView}
      value={source}
      onChange={onChange}
      readOnly={readOnly}
      indentWithTab={false}
      height="390px"
      placeholder="Выберите пример или вставьте аннотированную функцию"
      extensions={extensions}
      basicSetup={{
        foldGutter: false,
        foldKeymap: false,
        highlightActiveLine: false,
        highlightActiveLineGutter: false,
      }}
    />
  );
}
