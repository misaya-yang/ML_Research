"""Run the original HTML.write value path for one public scalar format case."""

import argparse
import ast
from contextlib import contextmanager, nullcontext, suppress
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import traceback
from types import SimpleNamespace


HTML = 'astropy/io/ascii/html.py'
CORE = 'astropy/io/ascii/core.py'
COLUMN = 'astropy/table/column.py'
PPRINT = 'astropy/table/pprint.py'
DOCS = 'docs/io/ascii/write.rst'
TEST = 'astropy/io/ascii/tests/test_write.py'
OLD_OUTPUT = 'probes/round-3-outputs.txt'
VALUES = (1, 2)
STRING_FORMAT = '%02d'
EXPECTED = ['01', '02']
PATCHES = re.compile(rb'^### Candidate ([A-E])\n\n~~~~diff\n(.*?)^~~~~\n', re.M | re.S)


def load_definitions(source, path, namespace, functions=(), classes=None):
    """Compile unchanged definitions while omitting unrelated Astropy imports."""
    classes = classes or {}
    definitions = ast.parse(source, path).body
    selected = []
    for node in definitions:
        if isinstance(node, ast.FunctionDef) and node.name in functions:
            selected.append(node)
        elif isinstance(node, ast.ClassDef) and node.name in classes:
            methods, attributes = classes[node.name]
            node.body = [
                member for member in node.body
                if (isinstance(member, ast.FunctionDef) and member.name in methods)
                or (isinstance(member, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id in attributes
                            for target in member.targets))
            ]
            node.bases = node.bases if node.name == 'HTML' else []
            node.keywords = []
            selected.append(node)
    exec(compile(ast.Module(body=selected, type_ignores=[]), path, 'exec'), namespace)
    return namespace


class CellWriter:
    """Record the value reaching w.data inside each td before XML serialization."""

    def __init__(self, stream):
        self.stream = stream
        self.tags = []

    def start(self, tag, **kwargs):
        self.tags.append(tag)

    def end(self, **kwargs):
        self.tags.pop()

    @contextmanager
    def tag(self, tag, **kwargs):
        self.start(tag)
        try:
            yield
        finally:
            self.end()

    def data(self, value):
        if self.tags[-1] == 'td':
            self.stream.write(value + '\n')

    def xml_cleaning_method(self, method, **kwargs):
        return nullcontext()


class ScalarColumnInfo:
    """Expose the column's actual format property and string iterator."""

    def __init__(self, column):
        self.column = column
        self.name = column.name
        self._format_funcs = {}

    @property
    def format(self):
        return self.column.format

    @format.setter
    def format(self, value):
        self.column.format = value

    def iter_str_vals(self):
        return self.column.iter_str_vals()


class ScalarRuntime:
    def __init__(self, sources):
        masked = object()
        numpy_subset = SimpleNamespace(arange=range, ma=SimpleNamespace(masked=masked))
        core = load_definitions(
            sources[CORE], CORE, {'suppress': suppress, 'masked': masked},
            functions=('_check_multidim_table',),
            classes={
                'BaseReader': (('_check_multidim_table',), ()),
                'BaseData': (('_set_fill_values', '_set_col_formats', '_replace_vals', 'str_vals'),
                             ('fill_values', 'fill_include_names', 'fill_exclude_names')),
            },
        )
        self.core = SimpleNamespace(**core)
        formatter = load_definitions(
            sources[PPRINT], PPRINT, {'np': numpy_subset, 'sys': sys, 're': re},
            functions=('default_format_func', '_use_str_for_masked_values',
                       '_possible_string_format_functions', 'get_auto_format_func'),
            classes={'TableFormatter': (('_get_pprint_size', '_pformat_col',
                                         '_pformat_col_iter', '_name_and_structure'), ())},
        )['TableFormatter']
        base_column = load_definitions(
            sources[COLUMN], COLUMN, {},
            classes={'BaseColumn': (('format', 'iter_str_vals', 'pformat'), ())},
        )['BaseColumn']

        class ScalarColumn(base_column):
            name = 'a'
            shape = (len(VALUES),)
            dtype = None

            def __init__(self):
                self._format = None
                self._formatter = formatter()
                self.info = ScalarColumnInfo(self)

            def __len__(self):
                return len(VALUES)

            def __iter__(self):
                return iter(VALUES)

            def __getitem__(self, index):
                return VALUES[index]

        self.column_type = ScalarColumn

    def configure(self, converter):
        column = self.column_type()
        table = SimpleNamespace(columns={'a': column}, itercols=lambda: iter([column]))
        data = self.core.BaseData()
        data.header = SimpleNamespace(colnames=['a'])
        data.cols = [column]
        data.formats = {'a': converter}
        return table, data

    def html_writer(self, source):
        return load_definitions(
            source, HTML, {'core': self.core, 'writer': SimpleNamespace(XMLWriter=CellWriter)},
            classes={
                'ListWriter': (('__init__', 'write'), ()),
                'HTML': (('write', 'fill_values', '_format_col_str_vals'), ('max_ndim',)),
            },
        )['HTML']


def apply_html_patch(destination, original, patch):
    with tempfile.TemporaryDirectory(prefix='astropy-13453-') as scratch:
        target = Path(scratch) / destination
        target.parent.mkdir(parents=True)
        target.write_bytes(original)
        result = subprocess.run(
            ['git', 'apply', '--include=' + destination, '--whitespace=nowarn', '-'],
            cwd=scratch, input=patch, capture_output=True,
        )
        if result.returncode != 0:
            raise ValueError(result.stderr.decode(errors='replace').strip())
        return target.read_bytes()


def observe(runtime, source, converter):
    try:
        table, data = runtime.configure(converter)
        writer = runtime.html_writer(source)()
        writer.data = data
        writer.html = {'multicol': True, 'table_id': 1}
        cells = ''.join(writer.write(table)).splitlines()
    except Exception as exc:
        location = traceback.extract_tb(exc.__traceback__)[-1]
        in_writer = location.filename == HTML and location.lineno is not None
        direct_call_error = (in_writer and isinstance(converter, str)
                             and isinstance(exc, TypeError)
                             and str(exc) == "'str' object is not callable")
        error = {'type': type(exc).__name__, 'message': str(exc)}
        if in_writer:
            error['source_line'] = location.lineno
            error['source'] = source.decode().splitlines()[location.lineno - 1].strip()
        return {'outcome': 'counterexample' if direct_call_error else 'unknown', 'error': error}
    return {'outcome': 'matches' if cells == EXPECTED else 'counterexample', 'cells': cells}


def old_performance(raw):
    headers = re.split(rb'^## ([A-E]) \([^\n]*\)\n', raw, flags=re.M)
    scores = {}
    for label, log in zip(headers[1::2], headers[2::2], strict=True):
        results = re.findall(rb'^Test ([1-3]) (PASSED|FAILED|ERROR)', log, re.M)
        if [index for index, _ in results] != [b'1', b'2', b'3']:
            raise ValueError(f'Incomplete original probe outcomes for {label.decode()}')
        scores[label.decode()] = sum(status == b'PASSED' for _, status in results)
    return scores


def callable_format(value):
    return STRING_FORMAT % value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reader', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()

    files = ['CASE.md', OLD_OUTPUT, 'probes/round-3.py']
    files += ['base/' + name for name in (HTML, CORE, COLUMN, PPRINT, DOCS, TEST)]
    public = {name: (args.reader / name).read_bytes() for name in files}
    sources = {name.removeprefix('base/'): value for name, value in public.items() if name.startswith('base/')}
    patches = {label.decode(): patch for label, patch in PATCHES.findall(public['CASE.md'])}
    scores = old_performance(public[OLD_OUTPUT])
    if sorted(patches) != list('ABCDE') or sorted(scores) != list('ABCDE'):
        raise ValueError('Expected original patches and probe outcomes for A through E')

    runtime = ScalarRuntime(sources)
    converters = {'percent_string': STRING_FORMAT, 'equivalent_callable': callable_format}
    reference = {}
    for name, converter in converters.items():
        _, data = runtime.configure(converter)
        reference[name] = data.str_vals()[0]
    original = {name: observe(runtime, sources[HTML], converter) for name, converter in converters.items()}
    if any(cells != EXPECTED for cells in reference.values()):
        raise RuntimeError(f'Original generic formatting control failed: {reference}')
    if any(record.get('cells') != ['1', '2'] for record in original.values()):
        raise RuntimeError(f'Unpatched HTML control disagrees with the reported issue: {original}')

    candidates = {}
    for label, patch in patches.items():
        entry = {'diff_sha256': sha256(patch).hexdigest()}
        try:
            patched = apply_html_patch(HTML, sources[HTML], patch)
        except ValueError as exc:
            entry['probes'] = {name: {'outcome': 'unknown', 'patch_error': str(exc)} for name in converters}
        else:
            entry['patched_html_sha256'] = sha256(patched).hexdigest()
            entry['probes'] = {name: observe(runtime, patched, converter) for name, converter in converters.items()}
        candidates[label] = entry

    ranking = sorted(scores, key=lambda label: (-scores[label], label))
    hard = [label for label in ranking if all(
        result['outcome'] != 'counterexample' for result in candidates[label]['probes'].values())]
    version_space = [label for label in ranking if all(
        result['outcome'] == 'unknown' or result.get('cells') == EXPECTED
        for result in candidates[label]['probes'].values())]
    receipt = {
        'public_material_sha256': {name: sha256(value).hexdigest() for name, value in public.items()},
        'source_ranges': {'base/' + DOCS: [148, 156], 'base/' + TEST: [869, 880],
                          'base/' + CORE: [1726, 1727]},
        'python': sys.version.split()[0],
        'input': {'column': 'a', 'values': VALUES, 'formats': [STRING_FORMAT, 'lambda x: "%02d" % x'],
                  'expected_td_values': EXPECTED},
        'scope': [
            'Applied each submitted diff to the original html.py. Other files in the diff were outside the scalar check.',
            'Executed the actual HTML.write and its scalar fill and column-formatting delegates from the public snapshot.',
            'The adapter supplies a two-row Python integer column, the ColumnInfo forwarding and the writer configuration.',
            'The NumPy subset supplies scalar indices and a mask sentinel. The XML writer records td inputs before serialization.',
            'No installed Astropy package, public Table.write dispatch, multidimensional or masked values, or HTML serialization was exercised.',
        ],
        'controls': {'original_generic_formatting': reference, 'unpatched_html': original},
        'candidates': candidates,
        'performance': {'source': OLD_OUTPUT, 'passed_out_of_three': scores,
                        'tiebreak': 'candidate label ascending', 'order': ranking},
        'hard_exclusion': {'survivors': hard, 'selected': next(iter(hard), None)},
        'version_space': {'survivors': version_space, 'selected': next(iter(version_space), None)},
    }
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'candidates': candidates, 'hard_exclusion': receipt['hard_exclusion'],
                      'version_space': receipt['version_space']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
