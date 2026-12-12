"""Materialize only Tiny AGI's portable core, never the example game or platform code."""
from pathlib import Path
import hashlib
import re
import subprocess
import tarfile

REV = 'ed89e6554ad9d967e2ec62a59069a221b3cf5a4d'
SHA = 'ef4eda21948e01c10348b8ace2714c16ef3a20e79c20bcb0101f1f82bac9d703'
HERE = Path(__file__).resolve().parent


def dispatch(text):
    # Upstream dispatches through unprototyped function pointers. Generate
    # type-checked calls, reading each operand in bytecode order first.
    tests = re.findall(r'TEST\((\w+), (\d+)\)', text)
    actions = re.findall(r'ACTION\("[^"]+", (\w+), (\d+)\)', text)
    assert len(actions) == 174 and len(tests) == 19, (len(actions), len(tests))
    actions.append(('set_pri_base', '1'))  # 174 in AGI v3
    code = []
    for kind, table in [('test', tests), ('action', actions)]:
        is_test = kind == 'test'
        ret = 'bool' if is_test else 'void'
        code.append(f'static {ret} run_{kind}(uint8_t op) {{\n    switch(op) {{')
        for op, (func, count) in enumerate(table):
            if func == 'NULL':
                continue
            code.append(f'    case {op}: {{')
            args = [f'p{i}' for i in range(int(count))]
            for arg in args:
                code.append(f'        uint8_t {arg} = next_data();')
            call = f'{func}({", ".join(args)})'
            code.append('        ' + (f'return {call};' if is_test else f'{call}; break;') + '\n    }')
        code.append(f'    default: panic("Unknown {kind} %d", op);\n    }}')
        if is_test:
            code.append('    return false;')
        code.append('}')
    text = text[:text.index('/* Test definitions')] + text[text.index('const char* get_message'):]
    text = text[:text.index('bool doTest')] + '\n'.join(code) + '\n' + text[text.index('void step()'):]
    text = text.replace('doTest(opcode)', 'run_test(opcode)')
    return text[:text.index('//printf("Logic %d:')] + 'run_action(opcode);\n\t\t}\n\t}\n}\n\n' + text[text.index('void set_dir_from_move_distance'):]


def prepare(out):
    archive = out / 'tiny.tar.gz'
    if not archive.exists():
        subprocess.run(['curl', '-fsSL', '--retry', '3', '-o', archive,
                        'https://codeload.github.com/r1sc/tiny_agi/tar.gz/' + REV], check=True)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
        raise ValueError(f'Unexpected Tiny AGI archive, remove {archive} to retry')
    base = out / 'tiny-agi'
    sources = []
    with tarfile.open(archive) as tar:
        for item in tar:
            rel = item.name.partition('/')[2]
            if not item.isfile() or not re.fullmatch(r'LICENSE|agi/src/(commands/)?\w+\.[ch]', rel):
                continue
            dest = base / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(tar.extractfile(item).read())
            if dest.suffix == '.c' and dest.name != 'vol.c':
                sources.append(dest)
    src = base / 'agi/src'
    subprocess.run(['patch', '-s', '-p1', '-i', HERE / 'core.patch'], cwd=src, check=True)
    interpreter = src / 'interpreter.c'
    interpreter.write_text(dispatch(interpreter.read_text()))
    return src, sorted(sources)
