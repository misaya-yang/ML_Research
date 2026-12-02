"""Read the archived agent decisions and score the two printed HumanEval programs."""

import ast
import gzip
import hashlib
import json
import re
import subprocess
import sys
import textwrap
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
DEFAULT = ROOT / 'results/local_runs/shared-assumption-failures-20261202'


def read_json(path):
    return json.loads(path.read_bytes())


def selection(folder):
    trace = read_json(folder / 'ensemble_selector.json')
    grades = read_json(folder / 'ensemble_labels.json')['patch_to_results']
    patches = [candidate['patch'] for candidate in trace['candidates']]
    assert len(set(patches)) == len(grades) and set(patches) == set(grades)
    chosen = trace['selected_patch']
    tag = re.search(r'<chosen_candidate_fix_id>\s*(\d+)\s*</chosen_candidate_fix_id>',
                    trace['messages'][-1]['content'])
    assert trace['state'] == 'DONE' and int(tag[1]) == chosen
    return {
        'candidate_patch_sha256_in_presentation_order': [
            hashlib.sha256(patch.encode()).hexdigest() for patch in patches
        ],
        'official_harness_grades_from_archive': [grades[patch] for patch in patches],
        'selected_zero_based_index': chosen,
        'selected_passed': grades[patches[chosen]],
        'original_exit_codes': [x['exit_code'] for x in trace['original_codebase_outputs']],
        'candidate_exit_codes_by_round': [
            [x['exit_code'] for x in row] for row in trace['edited_codebase_outputs']
        ],
        'final_logs_with_masked_constant_future_warning': [
            i for i, log in enumerate(trace['edited_codebase_outputs'][-1])
            if any('FutureWarning' in line and 'MaskedConstant' in line
                   for line in log['stdout'].splitlines())
        ],
    }


def html_witness(folder):
    # Local execution of the recorded scalar formatting expression, with an input
    # selected from the original repository's public tests. No candidate patch is run.
    preexisting_test = (folder / 'base_astropy--io--ascii--tests--test_write.py').read_text()
    old_test_line = next(line for line in preexisting_test.splitlines()
                         if "formats={'a': '%02d', 'b': '%.2f'}" in line)
    formats = ast.literal_eval(old_test_line.split('formats=', 1)[1].rsplit(')', 1)[0])
    fmt = formats['a']
    trace = read_json(folder / 'ensemble_selector.json')
    patch = trace['candidates'][trace['selected_patch']]['patch']
    assert 'format_func = self.data.formats[col.info.name]' in patch
    assert '(str(format_func(x)) for x in col)' in patch
    value = 2
    try:
        str(fmt(value))
    except TypeError as exc:
        return {'source_test_format': fmt, 'value': value,
                'documented_percent_format_output': fmt % value,
                'selected_scalar_expression': 'str(format_func(x))',
                'python_exception': str(exc), 'other_candidates_executed': False}
    raise AssertionError('The selected formatting expression unexpectedly succeeded.')


def printed_program(section):
    lines = section.splitlines()
    start = next(i for i, line in enumerate(lines) if line.lstrip().startswith('for i in range('))
    loop = textwrap.dedent('\n'.join(lines[start:start + 4]))
    body = 'def can_arrange(arr):\n' + textwrap.indent(loop, '    ')
    # This is the four-line body printed in the pinned paper. The paper's prose,
    # docstrings and examples are not executable parts of the reconstruction.
    namespace = {'__builtins__': {'len': len, 'range': range}}
    exec(compile(body, 'Chen_Figure_7', 'exec'), namespace)
    return namespace['can_arrange']


def human_eval(folder):
    pdf = folder / 'chen_2025_acl.pdf'
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == (
        'a9068bcf89c62527d03f0116386e14372e9550b324a36e4fdb1af694775fa1b9')
    figure = subprocess.check_output(['pdftotext', '-layout', '-f', '16', '-l', '18',
                                      str(pdf), '-'], text=True)
    initial = printed_program(figure.split('Here is the completed code:', 1)[1])
    revision = printed_program(figure.split('Post-Execution Self-Debugging w/ detail', 1)[1])
    with gzip.open(folder / 'humaneval_b9453e8.jsonl.gz', 'rt') as data:
        row = next(item for item in map(json.loads, data) if item['task_id'] == 'HumanEval/135')
    checks = []
    for statement in ast.parse(row['test']).body[0].body:
        assert isinstance(statement, ast.Assert)
        test = statement.test
        assert isinstance(test, ast.Compare) and isinstance(test.ops[0], ast.Eq)
        values = ast.literal_eval(test.left.args[0])
        expected = ast.literal_eval(test.comparators[0])
        checks.append({'input': values, 'expected': expected,
                       'initial': initial(values), 'revision': revision(values)})
    return {'official_assertions': checks,
            'passed_assertions': {name: sum(row[name] == row['expected'] for row in checks)
                                  for name in ('initial', 'revision')},
            'logged_self_test_input': [5, 4, 3, 2, 1], 'logged_self_test_claim': 1,
            'initial_on_self_test': initial([5, 4, 3, 2, 1]),
            'revision_on_self_test': revision([5, 4, 3, 2, 1])}


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) == 2 else DEFAULT
    no_pass = read_json(folder / 'astropy_13033/ensemble_labels.json')['patch_to_results']
    own_pool = read_json(folder / 'astropy_13453/labels.json')['patch_to_results']
    print(json.dumps({
        'astropy_13236_ensemble': selection(folder / 'astropy_13236'),
        'astropy_13453_ensemble': selection(folder / 'astropy_13453'),
        'astropy_13033_ensemble_grade_counts': [sum(no_pass.values()), len(no_pass)],
        'astropy_13453_own_grade_counts': [sum(value['resolved'] for value in own_pool.values()),
                                          len(own_pool)],
        'astropy_13453_public_string_input': html_witness(folder / 'astropy_13453'),
        'HumanEval_135': human_eval(folder),
    }, indent=2))


if __name__ == '__main__':
    main()
