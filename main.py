import argparse
import sys
from pathlib import Path

from core.classes import Failed, Unknown
from verifier import verify


def main():
    parser = argparse.ArgumentParser(description='Верификатор частичной корректности')
    parser.add_argument('file', type=Path)
    parser.add_argument('--backend', choices=['both', 'z3', 'sat'], default='both')
    parser.add_argument('--bool', action='append', default=[], metavar='NAME')
    parser.add_argument('--type', action='append', default=[], metavar='NAME:TYPE',
                        help='int, real, rat, bool, poly (целые коэффициенты c0, c1, c2)')
    parser.add_argument('--timeout', type=int, default=5000)
    parser.add_argument('--max-steps', type=int, default=200000)
    parser.add_argument('--show-vc', action='store_true')
    args = parser.parse_args()
    try:
        types = {}
        for item in args.type:
            name, kind = item.split(':', 1)
            if not name or (name in types and types[name] != kind):
                raise ValueError(f'Некорректный тип: {item}')
            types[name] = kind
        for name in args.bool:
            if name in types and types[name] != 'bool':
                raise ValueError(f'Конфликт типов: {name}')
            types[name] = 'bool'
        if args.timeout <= 0 or args.max_steps <= 0:
            raise ValueError('Ограничения должны быть положительными')
        result = verify(args.file.read_text(encoding='utf-8-sig'), backend=args.backend, variable_types=types, timeout_ms=args.timeout, max_steps=args.max_steps)
    except Exception as error:
        print(f'{type(error).__name__}: {error}', file=sys.stderr)
        return 2
    print(f'Программа: {result.program.name}')
    for check in result.checks:
        print(f'\n{check.vc.id}: {check.verdict}')
        print(check.vc.description)
        if args.show_vc:
            print(check.vc.formula)
        for name, answer in [('Z3', check.z3), ('SAT', check.sat)]:
            if answer is None:
                continue
            verdict = answer.verdict
            print(f'  {name}: {type(verdict).__name__}')
            if isinstance(verdict, Failed):
                print(f'  Модель нарушения VC: {verdict.model}')
            elif isinstance(verdict, Unknown):
                print(f'  Причина: {verdict.reason}')
    print(f'\nИтог: {result.verdict}')
    return {'Proved': 0, 'Failed': 1, 'Unknown': 2, 'Conflict': 3}[result.verdict]


if __name__ == '__main__':
    sys.exit(main())
