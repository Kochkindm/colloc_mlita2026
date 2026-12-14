import { Alert, Paper, Skeleton, Stack, Title } from "@mantine/core";
import { lazy, Suspense } from "react";
import type { SourcePanelProps } from "./SourcePanel.types";

const SourceEditor = lazy(() => import("./SourceEditor/SourceEditor"));

export function SourcePanel({ issue, ...editor }: SourcePanelProps) {
  return (
    <Paper component="section" id="source" withBorder p="md" radius="md">
      <Stack gap="sm">
        <Title order={2} size="h4">
          Исходный код
        </Title>
        <Paper withBorder radius="sm" style={{ overflow: "hidden" }}>
          <Suspense fallback={<Skeleton h={390} />}>
            <SourceEditor {...editor} />
          </Suspense>
        </Paper>
        {issue && (
          <Alert
            color="red"
            role="alert"
            title="Ошибка проверки"
            style={{ overflowWrap: "anywhere" }}
          >
            {issue.line != null &&
              `Строка ${issue.line}${issue.column ? `, столбец ${issue.column}` : ""}. `}
            {issue.message}
          </Alert>
        )}
      </Stack>
    </Paper>
  );
}
