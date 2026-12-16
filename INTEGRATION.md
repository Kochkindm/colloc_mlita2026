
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

По умолчанию вызываются оба решателя. SAT возвращает Unknown для неподдерживаемой арифметики. Можно выбрать --backend z3 или --backend sat. Для SAT без Z3 установка z3-solver не требуется. Типы по умолчанию int; булевы переменные задаются через --bool NAME, остальные через --type NAME:TYPE (int, real, rat, bool). Типы задаёт пользователь, автоматического вывода нет. --show-vc выводит AST формулы. --timeout задаёт тайм-аут Z3 в миллисекундах, --max-steps задаёт максимальное количество шагов SAT.

## Интерфейс для UI

```python
from verifier import verify

result = verify(source, variable_types={'flag': 'bool'})
print(result.verdict)
for check in result.checks:
    print(check.vc, check.z3, check.sat, check.verdict)
```

Цепочка: parse(source) -> generate(program), внутри которого вызывается wp -> solve каждого VC двумя решателями -> агрегированный результат.
Если решатели дают противоположные определённые ответы, статус Conflict. Unknown одного решателя не отменяет определённый ответ другого. Общий Proved требует доказательства всех VC. Failed означает нарушение хотя бы одного VC, а не обязательно достижимый контрпример исполнения программы (особенно для инварианта). Проверяется частичная корректность, не завершение. Поле `source_line` содержит номер строки исходника, начиная с 1. Для проваленного основного VC по модели определяется строка return, assert или инварианта на входе в цикл. Если путь установить не удалось, используется строка def. Условие выхода из цикла — на `while`, а условие сохранения инварианта — на комментарий `# invariant`.

Коды выхода CLI: 0 Proved, 1 Failed, 2 Unknown или ошибка запуска, 3 Conflict.

