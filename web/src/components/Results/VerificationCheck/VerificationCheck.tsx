import {
  Accordion,
  Anchor,
  Badge,
  Code,
  Group,
  Stack,
  Text,
} from "@mantine/core";
import { SolverDetails } from "./SolverDetails/SolverDetails";
import { solvers, verdicts } from "../verdicts";
import type { VerificationCheckProps } from "./VerificationCheck.types";

export function VerificationCheck({ check, onJump }: VerificationCheckProps) {
  const { line } = check;
  const verdict = verdicts[check.verdict];
  const answers = solvers.flatMap(({ key, label }) => {
    const result = check[key];
    return result ? [{ label, result }] : [];
  });

  return (
    <Accordion.Item value={check.id}>
      <Accordion.Control>
        <Stack gap="xs">
          <Group gap="xs">
            <Badge color={verdict.color} autoContrast>
              {verdict.label}
            </Badge>
            {line != null && (
              <Text size="xs" c="gray.7">
                Строка {line}
              </Text>
            )}
          </Group>
          <Text size="sm" fw={500} style={{ overflowWrap: "anywhere" }}>
            {check.description}
          </Text>
          <Group gap="xs">
            {answers.map(({ label, result }) => (
              <Badge
                key={label}
                color={verdicts[result.verdict].color}
                autoContrast
                tt="none"
              >
                {label} · {verdicts[result.verdict].label}
              </Badge>
            ))}
          </Group>
        </Stack>
      </Accordion.Control>
      <Accordion.Panel>
        <Stack gap="sm">
          {line != null && (
            <Anchor href="#source" size="sm" onClick={() => onJump(line)}>
              К строке {line} в коде
            </Anchor>
          )}
          {answers.map(({ label, result }) => (
            <SolverDetails
              key={label}
              label={label}
              result={result}
              isLoop={check.id.startsWith("loop_")}
            />
          ))}
          <Code
            block
            style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}
          >
            {check.formula}
          </Code>
        </Stack>
      </Accordion.Panel>
    </Accordion.Item>
  );
}
