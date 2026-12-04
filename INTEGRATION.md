# Интеграция ролей 2-6

Исходные файлы core, programs и существующие тесты сохранены без изменений.
Добавлены verifier.py, main.py, requirements.txt и tests/test_integration.py.

## Запуск

Из корня проекта, Python 3.10 или новее:

```powershell
python -m pip install -r requirements.txt
python main.py programs/nzer_n_b/correct.py
python main.py programs/nzer_n_b/broken.py
python main.py programs/boolean_flags/correct.py --bool flag
python main.py programs/boolean_flags/broken.py --bool flag
python main.py programs/boolean_flags/loop.py --bool flag
python -m pytest -q
```

По умолчанию вызываются оба решателя. SAT возвращает Unknown для неподдерживаемой арифметики. Можно выбрать --backend z3 или --backend sat. Для SAT без Z3 установка z3-solver не требуется. Типы по умолчанию int; булевы переменные задаются через --bool NAME, остальные через --type NAME:TYPE (int, real, rat, bool). Типы задаёт пользователь, автоматического вывода нет. --show-vc выводит AST формулы. --timeout задаёт тайм-аут Z3 в миллисекундах, --max-steps задаёт бюджет SAT.

## Интерфейс для UI

```python
from verifier import verify

result = verify(source, variable_types={'flag': 'bool'})
print(result.verdict)
for check in result.checks:
    print(check.vc, check.z3, check.sat, check.verdict)
```

Цепочка: parse(source) -> generate(program), внутри которого вызывается wp -> solve каждого VC двумя решателями -> агрегированный результат.
Если решатели дают противоположные определённые ответы, статус Conflict. Unknown одного решателя не отменяет определённый ответ другого. Общий Proved требует доказательства всех VC. Failed означает нарушение хотя бы одного VC, а не обязательно достижимый контрпример исполнения программы (особенно для инварианта). Проверяется частичная корректность, не завершение. Номера строк отсутствуют в текущем генераторе VC.

Коды выхода CLI: 0 Proved, 1 Failed, 2 Unknown или ошибка запуска, 3 Conflict.

## Проверка

127 тестов пройдено локально, включая 4 новых интеграционных теста без Z3. 8 новых тестов с Z3 пропущены из-за отсутствия зависимости; исходные тесты Z3 и сравнения SAT с Z3 не запускались. Все 9 примеров успешно разобраны и преобразованы в VC. Булевы примеры проверены SAT: correct и loop Proved, broken Failed. Арифметические примеры с Z3 ещё необходимо проверить. Ожидания тестов основаны на назначении примеров, а не на фактически полученных результатах Z3.

Ограничения исходных модулей не устранялись; это интеграция существующего ядра, а не полный аудит математической корректности. Графический UI не добавлен.
