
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

По умолчанию вызываются оба решателя. SAT возвращает Unknown для неподдерживаемой арифметики. Можно выбрать --backend z3 или --backend sat. Для SAT без Z3 установка z3-solver не требуется. Типы по умолчанию int; булевы переменные задаются через --bool NAME, остальные через --type NAME:TYPE (int, real, rat, bool, poly). Типы задаёт пользователь, автоматического вывода нет. --show-vc выводит AST формулы. --timeout задаёт тайм-аут Z3 в миллисекундах, --max-steps задаёт максимальное количество шагов SAT.

## Тип poly

Для параметра p выберите в настройках «Многочлены (poly)» и введите p, передайте --type p:poly в CLI или variable_types={'p': 'poly'} в verify. Многочлен имеет вид p.c0 + p.c1*x + p.c2*x². Коэффициенты целые и доступны только для чтения. В коде и аннотациях можно сравнивать коэффициенты и использовать их в арифметических выражениях. Например, условие result == 2 * p.c2 проверяет линейный коэффициент производной. Результат функции скалярный. Для арифметики выберите Z3 или оба решателя. Для локальных дробных переменных в циклах задавайте real явно.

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

