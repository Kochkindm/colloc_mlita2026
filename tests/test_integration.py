from pathlib import Path

import pytest

from verifier import verify


ROOT = Path(__file__).resolve().parents[1] / 'programs'


@pytest.mark.parametrize('name,expected,count', [('correct', 'Proved', 1), ('broken', 'Failed', 1), ('loop', 'Proved', 3)])
def test_boolean_pipeline(name, expected, count):
    source = (ROOT / 'boolean_flags' / f'{name}.py').read_text(encoding='utf-8')
    result = verify(source, backend='sat', variable_types={'flag': 'bool'})
    assert result.verdict == expected
    assert len(result.checks) == count


def test_arithmetic_sat_unknown():
    source = (ROOT / 'nzer_n_b' / 'correct.py').read_text(encoding='utf-8')
    assert verify(source, backend='sat').verdict == 'Unknown'


@pytest.mark.parametrize('folder', ['nzer_n_b', 'poz_z_d', 'com_nn_d', 'boolean_flags'])
@pytest.mark.parametrize('name,expected', [('correct', 'Proved'), ('broken', 'Failed')])
def test_both_backends(folder, name, expected):
    pytest.importorskip('z3')
    source = (ROOT / folder / f'{name}.py').read_text(encoding='utf-8')
    types = {'flag': 'bool'} if folder == 'boolean_flags' else {}
    result = verify(source, variable_types=types)
    assert result.verdict == expected
    assert all(c.z3 is not None for c in result.checks)
