import {
  Accordion,
  Alert,
  Code,
  Group,
  Paper,
  Stack,
  Text,
  Title,
} from "@mantine/core";
import { VerificationCheck } from "./VerificationCheck/VerificationCheck";
import { verdicts } from "./verdicts";
import type { ResultsProps } from "./Results.types";

export function Results({ run, onSelect, onJump }: ResultsProps) {
  let content;
  if (run.status === "done") {
    const { result, selected } = run;
    const summary = verdicts[result.verdict];
    const proved = result.checks.filter(
      ({ verdict }) => verdict === "Proved",
    ).length;

    content = (
      <>
        <Alert color={summary.color} title={summary.label}>
          <Group justify="space-between" gap="xs">
            <Code maw="100%" style={{ overflowWrap: "anywhere" }}>
              {result.program}
            </Code>
            <Text size="sm">
              Доказано условий: {proved} из {result.checks.length}
            </Text>
          </Group>
        </Alert>
        <Accordion variant="separated" value={selected} onChange={onSelect}>
          {result.checks.map((check) => (
            <VerificationCheck key={check.id} check={check} onJump={onJump} />
          ))}
        </Accordion>
      </>
    );
  } else if (run.status === "error") {
    const { issue } = run;
    content = (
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
    );
  } else {
    content = (
      <Text c="gray.7" size="sm">
        {run.status === "checking"
          ? "Проверяем условия корректности…"
          : "Здесь появятся вердикт и условия корректности."}
      </Text>
    );
  }

  return (
    <Paper component="section" withBorder p="md" radius="md">
      <Stack gap="sm" aria-live="polite">
        <Title order={2} size="h4">
          Результат проверки
        </Title>
        {content}
      </Stack>
    </Paper>
  );
}
