import { Paper, Skeleton, Stack, Title } from "@mantine/core";
import { lazy, Suspense } from "react";
import type { SourceEditorProps } from "./SourceEditor/SourceEditor.types";

const SourceEditor = lazy(() => import("./SourceEditor/SourceEditor"));

export function SourcePanel(editor: SourceEditorProps) {
  return (
    <Paper component="section" id="source" withBorder p="md" radius="md">
      <Stack gap="sm">
        <Title order={2} size="h4">
          Исходный код
        </Title>
        <Paper withBorder radius="sm" style={{ overflow: "hidden" }}>
          <Suspense fallback={<Skeleton h={780} />}>
            <SourceEditor {...editor} />
          </Suspense>
        </Paper>
      </Stack>
    </Paper>
  );
}
