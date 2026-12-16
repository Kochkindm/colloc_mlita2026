import { Accordion, Group, NativeSelect, TagsInput, Text } from "@mantine/core";
import type { Backend } from "@/api/contracts";
import type { VerificationSettingsProps } from "./VerificationSettings.types";

const variableFields = [
  { type: "bool", label: "Булевы (bool)" },
  { type: "rat", label: "Рациональные (rat)" },
  { type: "real", label: "Вещественные (real)" },
  { type: "poly", label: "Многочлены (poly)" },
] as const;

export function VerificationSettings({
  draft,
  disabled,
  onChange,
}: VerificationSettingsProps) {
  const variables = Object.entries(draft.variableTypes);

  return (
    <Accordion mt="sm" variant="unstyled">
      <Accordion.Item value="settings">
        <Accordion.Control px={0} w="max-content">
          Настройки проверки
        </Accordion.Control>
        <Accordion.Panel>
          <NativeSelect
            label="Решатель"
            value={draft.backend}
            disabled={disabled}
            onChange={(event) =>
              onChange({ backend: event.currentTarget.value as Backend })
            }
            data={[
              { value: "both", label: "Z3 и SAT (DPLL)" },
              { value: "z3", label: "Только Z3" },
              { value: "sat", label: "Только SAT (DPLL)" },
            ]}
            w={190}
          />
          <Text size="sm" c="gray.7" mt="sm">
            По умолчанию переменные имеют тип int. Введите имя и нажмите Enter,
            чтобы задать другой тип.
          </Text>
          <Group mt="xs" align="start">
            {variableFields.map(({ type, label }) => (
              <TagsInput
                key={type}
                label={label}
                description={
                  type === "poly"
                    ? "Целые коэффициенты p.c0, p.c1, p.c2"
                    : undefined
                }
                isDuplicate={(name, tags) => tags.includes(name.trim())}
                disabled={disabled}
                placeholder="Имя переменной"
                value={variables
                  .filter(([, kind]) => kind === type)
                  .map(([name]) => name)}
                onChange={(names) => {
                  const trimmedNames = names
                    .map((name) => name.trim())
                    .filter(Boolean);
                  onChange({
                    exampleId: null,
                    variableTypes: Object.fromEntries([
                      ...variables.filter(([, kind]) => kind !== type),
                      ...trimmedNames.map((name) => [name, type] as const),
                    ]),
                  });
                }}
                w={200}
                maw="100%"
              />
            ))}
          </Group>
        </Accordion.Panel>
      </Accordion.Item>
    </Accordion>
  );
}
