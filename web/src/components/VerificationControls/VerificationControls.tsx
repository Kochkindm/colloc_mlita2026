import { Button, FileButton, Group, Paper, Select } from "@mantine/core";
import { useRef } from "react";
import { VerificationSettings } from "./VerificationSettings/VerificationSettings";
import type { VerificationControlsProps } from "./VerificationControls.types";

export function VerificationControls({
  examples,
  examplesUnavailable,
  draft,
  checking,
  reading,
  onExample,
  onOpen,
  onVerify,
  onChange,
}: VerificationControlsProps) {
  const resetFile = useRef<() => void>(null);
  const busy = checking || reading;
  const examplePlaceholder = draft.source ? "Свой код" : "Выберите пример";

  return (
    <Paper withBorder p="md" radius="md">
      <Group align="end">
        <Select
          label="Пример"
          placeholder={
            examplesUnavailable ? "Примеры недоступны" : examplePlaceholder
          }
          data={examples.map(({ id, label }) => ({ value: id, label }))}
          value={draft.exampleId}
          onChange={onExample}
          allowDeselect={false}
          disabled={busy || examples.length === 0}
          w={290}
          maw="100%"
        />
        <FileButton
          accept=".py"
          onChange={async (file) => {
            await onOpen(file);
            resetFile.current?.();
          }}
          resetRef={resetFile}
        >
          {(props) => (
            <Button
              {...props}
              variant="default"
              disabled={checking}
              loading={reading}
            >
              Открыть .py
            </Button>
          )}
        </FileButton>
        <Button
          onClick={onVerify}
          loading={checking}
          disabled={reading || !draft.source.trim()}
        >
          Проверить
        </Button>
      </Group>
      <VerificationSettings draft={draft} disabled={busy} onChange={onChange} />
    </Paper>
  );
}
