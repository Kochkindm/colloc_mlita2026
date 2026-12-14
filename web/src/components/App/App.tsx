import { Box, Container, Grid, Stack, Text, Title } from "@mantine/core";
import { useRef } from "react";
import { Results } from "../Results/Results";
import { SourcePanel } from "../SourcePanel/SourcePanel";
import { VerificationControls } from "../VerificationControls/VerificationControls";
import type { EditorNavigation } from "../SourcePanel/SourceEditor/SourceEditor.types";
import { useDraft } from "@/hooks/useDraft";
import { useVerification } from "@/hooks/useVerification";

const noFailedLines: readonly number[] = [];

export default function App() {
  const editor = useRef<EditorNavigation>(null);
  const { run, check, reportIssue, reset, selectCheck } = useVerification();
  const {
    examples,
    examplesUnavailable,
    draft,
    reading,
    updateDraft,
    selectExample,
    openFile,
  } = useDraft(reset, reportIssue);

  const issue = run.status === "error" ? run.issue : undefined;
  const checking = run.status === "checking";
  const failedLines =
    run.status === "done" ? run.result.failed_source_lines : noFailedLines;
  const activeCheck =
    run.status === "done"
      ? run.result.checks.find(({ id }) => id === run.selected)
      : undefined;

  return (
    <Box bg="gray.0" mih="100vh">
      <Container component="main" size="xl" py="xl">
        <Stack gap="lg">
          <Box component="header">
            <Title order={1}>Верификатор программ</Title>
            <Text c="gray.7">
              Проверка частичной корректности аннотированных Python-функций
            </Text>
          </Box>
          <VerificationControls
            examples={examples}
            examplesUnavailable={examplesUnavailable}
            draft={draft}
            checking={checking}
            reading={reading}
            onExample={selectExample}
            onOpen={openFile}
            onVerify={() => void check(draft)}
            onChange={updateDraft}
          />
          <Grid align="flex-start">
            <Grid.Col span={{ base: 12, md: 7 }}>
              <SourcePanel
                key={draft.documentId}
                ref={editor}
                issue={issue}
                source={draft.source}
                focusedLine={issue?.line ?? activeCheck?.line ?? failedLines[0]}
                errorLines={issue?.line != null ? [issue.line] : failedLines}
                readOnly={checking || reading}
                onChange={(source) => updateDraft({ source, exampleId: null })}
              />
            </Grid.Col>
            <Grid.Col span={{ base: 12, md: 5 }}>
              <Results
                run={run}
                onSelect={selectCheck}
                onJump={(line) => editor.current?.scrollToLine(line)}
              />
            </Grid.Col>
          </Grid>
        </Stack>
      </Container>
    </Box>
  );
}
