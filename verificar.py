"""Verifica os exemplos do livro.

Para cada arquivo de exemplo:
1. compila o trecho do livro (com `await` no nível do módulo, como no texto);
2. confere se todo nome usado está definido no próprio trecho, nas `auxiliares.py` da
   arquitetura ou na linha `# contexto:` do arquivo (variáveis que vêm do código ao redor,
   como `compra_id`) — o que sobra é um nome sem definição.

3. com --importar, importa cada módulo, para pegar erros que só aparecem ao carregar
   (importações relativas, nomes de outros módulos). Sem as bibliotecas instaladas, os
   clientes (Kafka, EventStoreDB, gRPC...) viram pendentes, e a importação funciona.

Uso: python verificar.py            (todos)
     python verificar.py event_driven
     python verificar.py --importar
"""
import ast, builtins, pathlib, re, sys, textwrap

RAIZ = pathlib.Path(__file__).parent
TRANSPORTES = {'kafka', 'pika', 'boto3', 'botocore', 'nats'}   # opcionais na biblioteca signals
FLAGS = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT


def trecho(texto: str) -> str:
    m = re.search(r'# \[livro\]\n(.*?)\n# \[/livro\]', texto, re.S)
    return m.group(1) if m else texto


MARCA = re.compile(r'^([ \t]*)(#|//) \[(/?)livro:([\w.-]+)\](.*)$')
FILTRO = re.compile(r'^([ \t]*)(#|//) \[(/?)(omitir|so|sem)(?:[@:]([\w.,-]+))?(?:: (.*))?\]$')


def regiao(texto: str, n) -> str:
    """Trecho N de um módulo completo, entre `# [livro:N]` e `# [/livro:N]` (ou `//`).

    N é o número do bloco no livro ou um nome (`# [livro:reservar_assentos]`). O trecho pode
    aparecer mais de uma vez no arquivo, e as partes são unidas com uma linha em branco.
    Um trecho M dentro de N: com resumo na marca (`# [livro:183] emit(...) como mostrado no
    Emitter`), aparece em N como esse comentário; sem resumo, aparece inteiro nos dois.

    Filtros, que podem se aninhar e valer só para alguns trechos:
      # [omitir] ... # [/omitir]            vira `...` no livro (`# [omitir: nota]`: `...  # nota`)
      # [omitir@64,109] ... # [/omitir]     vira `...` só nos trechos 64 e 109
      # [so:3] ... # [/so]                  linhas que aparecem só no trecho 3
      # [sem:84] ... # [/sem]               linhas que não aparecem no trecho 84
    """
    n = str(n)
    partes, atual, aninhado = [], None, None
    pilha = []                                          # (tipo, aplica)
    for linha in texto.split('\n'):
        f = FILTRO.match(linha)
        if f and atual is not None and aninhado is None:
            recuo, com, fim, tipo, ids, nota = f.groups()
            if fim:
                if pilha:
                    pilha.pop()
                continue
            alvo = set(ids.split(',')) if ids else None
            if tipo == 'omitir':
                aplica = alvo is None or n in alvo
                if aplica and not any(t == 'omitir' and ap for t, ap in pilha) and not _fora(pilha):
                    atual.append(f'{recuo}...' + (f'  {com} {nota}' if nota else ''))
            elif tipo == 'so':
                aplica = n not in (alvo or set())       # aplica = esconde
            else:
                aplica = n in (alvo or set())
            pilha.append((tipo, aplica))
            continue
        m = MARCA.match(linha)
        if m:
            recuo, com, fim, num, resto = m.groups()
            if num == n:
                if fim:
                    partes.append(textwrap.dedent('\n'.join(atual)).strip('\n'))
                    atual, pilha = None, []
                else:
                    atual = []
            elif atual is not None and aninhado is None and not fim and resto.strip() and not _fora(pilha):
                aninhado = num                          # com resumo: o trecho de dentro vira um comentário
                atual.append(f'{recuo}{com} {resto.strip()}')
            elif aninhado == num and fim:
                aninhado = None
            continue
        if atual is not None and aninhado is None and not _fora(pilha):
            atual.append(linha)
    return '\n\n'.join(partes)


def _fora(pilha) -> bool:
    return any(ap for _, ap in pilha)


def regioes(texto: str) -> list[str]:
    return sorted({m.group(4) for m in map(MARCA.match, texto.split('\n')) if m and not m.group(3)})


def definidos(arvore: ast.AST) -> set:
    nomes = set()
    for n in ast.walk(arvore):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            nomes.add(n.name)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            nomes.add(n.id)
        elif isinstance(n, ast.arg):
            nomes.add(n.arg)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                nomes.add((a.asname or a.name).split('.')[0])
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            nomes.update(n.names)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            nomes.add(n.name)
        elif isinstance(n, (ast.MatchAs, ast.MatchStar)) and getattr(n, 'name', None):
            nomes.add(n.name)
    return nomes


def usados(arvore: ast.AST) -> set:
    return {n.id for n in ast.walk(arvore) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}


def exportados(arquitetura: str) -> set:
    p = RAIZ / arquitetura / 'auxiliares.py'
    if not p.exists():
        return set()
    arvore = ast.parse(p.read_text())
    nomes = definidos(arvore)
    # from comum.x import * : inclui os nomes do módulo comum
    for n in ast.walk(arvore):
        if isinstance(n, ast.ImportFrom) and n.module and any(a.name == '*' for a in n.names):
            q = RAIZ / (n.module.replace('.', '/') + '.py')
            if q.exists():
                nomes |= definidos(ast.parse(q.read_text()))
    return nomes


def verificar_modulo(rel, texto) -> int:
    """Compila o módulo inteiro e cada trecho marcado; os nomes vêm do próprio módulo."""
    try:
        arvore = compile(texto, str(rel), 'exec', flags=ast.PyCF_ONLY_AST)
        compile(texto, str(rel), 'exec')
        for n in regioes(texto):
            compile(regiao(texto, n), f'{rel}[{n}]', 'exec', flags=FLAGS)
    except SyntaxError as e:
        print(f'SINTAXE  {rel}:{e.lineno}: {e.msg}')
        return 1
    faltam = usados(arvore) - definidos(arvore) - set(dir(builtins)) - {'__file__'}
    if faltam:
        print(f'NOMES    {rel}: {", ".join(sorted(faltam))}')
        return 1
    return 0


def verificar(filtro=None) -> int:
    falhas = 0
    total = 0
    for p in sorted(RAIZ.rglob('*.py')):
        rel = p.relative_to(RAIZ)
        if p.name in ('auxiliares.py', 'verificar.py', '__init__.py') or rel.parts[0].startswith('.'):
            continue
        if filtro and rel.parts[0] != filtro:
            continue
        total += 1
        texto = p.read_text()
        if '# [livro]' not in texto:                     # módulo completo (biblioteca, testes)
            falhas += verificar_modulo(rel, texto)
            continue
        codigo = trecho(texto)
        m = re.search(r'^# contexto: (.*)$', texto, re.M)
        contexto = set(re.split(r'[\s,]+', m.group(1).strip())) if m else set()
        try:
            arvore = compile(codigo, str(rel), 'exec', flags=FLAGS | ast.PyCF_ONLY_AST)
            compile(codigo, str(rel), 'exec', flags=FLAGS)
        except SyntaxError as e:
            print(f'SINTAXE  {rel}:{e.lineno}: {e.msg}')
            falhas += 1
            continue
        faltam = usados(arvore) - definidos(arvore) - set(dir(builtins)) - exportados(rel.parts[0]) - contexto
        if faltam:
            print(f'NOMES    {rel}: {", ".join(sorted(faltam))}')
            falhas += 1
    print(f'{total} exemplos verificados, {falhas} com problema')
    return falhas


def importar(filtro=None) -> int:
    import importlib
    sys.path.insert(0, str(RAIZ))
    falhas = total = 0
    for p in sorted(RAIZ.rglob('*.py')):
        rel = p.relative_to(RAIZ)
        if p.name in ('verificar.py', '__main__.py') or 'testes' in rel.parts or 'analise' in rel.parts:
            continue                                     # testes e notebooks executam ao importar
        if rel.parts[0].startswith('.'):
            continue                                     # .gerado/: os stubs gRPC gerados pelo laboratório
        if filtro and rel.parts[0] != filtro:
            continue
        modulo = '.'.join(rel.with_suffix('').parts).removesuffix('.__init__')
        total += 1
        try:
            importlib.import_module(modulo)
        except ModuleNotFoundError as e:
            if rel.parts[:2] == ('signal_driven', 'signals') and e.name in TRANSPORTES:
                continue                                 # tecnologia do Signal Stream não instalada: só carrega quando usada
            print(f'IMPORT   {rel}: {type(e).__name__}: {e}')
            falhas += 1
        except Exception as e:
            print(f'IMPORT   {rel}: {type(e).__name__}: {e}')
            falhas += 1
    print(f'{total} módulos importados, {falhas} com problema')
    return falhas


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    filtro = args[0] if args else None
    falhas = verificar(filtro)
    if '--importar' in sys.argv:
        falhas += importar(filtro)
    sys.exit(1 if falhas else 0)
