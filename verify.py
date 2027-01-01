import ast, builtins, pathlib, re, sys, textwrap

ROOT = pathlib.Path(__file__).parent
TRANSPORTS = {'kafka', 'pika', 'boto3', 'botocore', 'nats'}
FLAGS = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT


def passage(text: str) -> str:
    m = re.search(r'# \[book\]\n(.*?)\n# \[/book\]', text, re.S)
    return m.group(1) if m else text


BRAND = re.compile(r'^([ \t]*)(#|//) \[(/?)book:([\w.-]+)\](.*)$')
FILTER = re.compile(r'^([ \t]*)(#|//) \[(/?)(omit|so|sem)(?:[@:]([\w.,-]+))?(?:: (.*))?\]$')


def region(text: str, n) -> str:
    n = str(n)
    parts, current, nested = [], None, None
    stack = []
    for line in text.split('\n'):
        f = FILTER.match(line)
        if f and current is not None and nested is None:
            indent, com, end, type, ids, note = f.groups()
            if end:
                if stack:
                    stack.pop()
                continue
            target = set(ids.split(',')) if ids else None
            if type == 'omit':
                applies = target is None or n in target
                if applies and not any(t == 'omit' and ap for t, ap in stack) and not _outside(stack):
                    current.append(f'{indent}...' + (f'  {com} {note}' if note else ''))
            elif type == 'so':
                applies = n not in (target or set())
            else:
                applies = n in (target or set())
            stack.append((type, applies))
            continue
        m = BRAND.match(line)
        if m:
            indent, com, end, num, rest = m.groups()
            if num == n:
                if end:
                    parts.append(textwrap.dedent('\n'.join(current)).strip('\n'))
                    current, stack = None, []
                else:
                    current = []
            elif current is not None and nested is None and not end and rest.strip() and not _outside(stack):
                nested = num
                current.append(f'{indent}{com} {rest.strip()}')
            elif nested == num and end:
                nested = None
            continue
        if current is not None and nested is None and not _outside(stack):
            current.append(line)
    return '\n\n'.join(parts)


def _outside(stack) -> bool:
    return any(ap for _, ap in stack)


def regions(text: str) -> list[str]:
    return sorted({m.group(4) for m in map(BRAND.match, text.split('\n')) if m and not m.group(3)})


def defined(tree: ast.AST) -> set:
    names = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(n.name)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            names.add(n.id)
        elif isinstance(n, ast.arg):
            names.add(n.arg)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                names.add((a.asname or a.name).split('.')[0])
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            names.update(n.names)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            names.add(n.name)
        elif isinstance(n, (ast.MatchAs, ast.MatchStar)) and getattr(n, 'name', None):
            names.add(n.name)
    return names


def used(tree: ast.AST) -> set:
    return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}


def exported(architecture: str) -> set:
    p = ROOT / architecture / 'helpers.py'
    if not p.exists():
        return set()
    tree = ast.parse(p.read_text())
    names = defined(tree)
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and any(a.name == '*' for a in n.names):
            q = ROOT / (n.module.replace('.', '/') + '.py')
            if q.exists():
                names |= defined(ast.parse(q.read_text()))
    return names


def verify_module(rel, text) -> int:
    try:
        tree = compile(text, str(rel), 'exec', flags=ast.PyCF_ONLY_AST)
        compile(text, str(rel), 'exec')
        for n in regions(text):
            compile(region(text, n), f'{rel}[{n}]', 'exec', flags=FLAGS)
    except SyntaxError as e:
        print(f'SYNTAX  {rel}:{e.lineno}: {e.msg}')
        return 1
    missing = used(tree) - defined(tree) - set(dir(builtins)) - {'__file__'}
    if missing:
        print(f'NAMES    {rel}: {", ".join(sorted(missing))}')
        return 1
    return 0


def verify(filter=None) -> int:
    failures = 0
    total = 0
    for p in sorted(ROOT.rglob('*.py')):
        rel = p.relative_to(ROOT)
        if p.name in ('helpers.py', 'verify.py', '__init__.py') or rel.parts[0].startswith('.'):
            continue
        if filter and rel.parts[0] != filter:
            continue
        total += 1
        text = p.read_text()
        if '# [book]' not in text:
            failures += verify_module(rel, text)
            continue
        code = passage(text)
        m = re.search(r'^# context: (.*)$', text, re.M)
        context = set(re.split(r'[\s,]+', m.group(1).strip())) if m else set()
        try:
            tree = compile(code, str(rel), 'exec', flags=FLAGS | ast.PyCF_ONLY_AST)
            compile(code, str(rel), 'exec', flags=FLAGS)
        except SyntaxError as e:
            print(f'SYNTAX  {rel}:{e.lineno}: {e.msg}')
            failures += 1
            continue
        missing = used(tree) - defined(tree) - set(dir(builtins)) - exported(rel.parts[0]) - context
        if missing:
            print(f'NAMES    {rel}: {", ".join(sorted(missing))}')
            failures += 1
    print(f'{total} examples checked, {failures} with problems')
    return failures


def import_(filter=None) -> int:
    import importlib
    sys.path.insert(0, str(ROOT))
    failures = total = 0
    for p in sorted(ROOT.rglob('*.py')):
        rel = p.relative_to(ROOT)
        if p.name in ('verify.py', '__main__.py') or 'tests' in rel.parts or 'analysis' in rel.parts:
            continue
        if rel.parts[0].startswith('.'):
            continue
        if filter and rel.parts[0] != filter:
            continue
        module = '.'.join(rel.with_suffix('').parts).removesuffix('.__init__')
        total += 1
        try:
            importlib.import_module(module)
        except ModuleNotFoundError as e:
            if rel.parts[:2] == ('signal_driven', 'signals') and e.name in TRANSPORTS:
                continue
            print(f'IMPORT   {rel}: {type(e).__name__}: {e}')
            failures += 1
        except Exception as e:
            print(f'IMPORT   {rel}: {type(e).__name__}: {e}')
            failures += 1
    print(f'{total} modules imported, {failures} with problems')
    return failures


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    filter = args[0] if args else None
    failures = verify(filter)
    if '--import' in sys.argv:
        failures += import_(filter)
    sys.exit(1 if failures else 0)
