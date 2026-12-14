import { Code, Stack, Text } from "@mantine/core";
import type { SolverDetailsProps } from "./SolverDetails.types";

export function SolverDetails({ label, result, isLoop }: SolverDetailsProps) {
  if (result.verdict === "Proved") return null;
  if (result.verdict === "Unknown") {
    return (
      <Text size="sm">
        <b>{label}:</b> {result.reason}
      </Text>
    );
  }

  const values = Object.entries(result.model).map(
    ([name, value]) => `${name} = ${value}`,
  );
  return (
    <Stack gap={4}>
      <Text size="sm" fw={600}>
        {label} · Контрпример к условию
      </Text>
      {values.length > 0 ? (
        <Code
          block
          style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}
        >
          {values.join("\n")}
        </Code>
      ) : (
        <Text size="sm">Условие нарушается без присваивания переменным.</Text>
      )}
      {isLoop && (
        <Text size="xs" c="gray.7">
          Значения описывают состояние в проверке цикла.
        </Text>
      )}
    </Stack>
  );
}
