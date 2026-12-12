"""Build the host runner or an ARM64 Q9 command using the sibling Q9 trees."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from stories import DEFAULT, catalog, stage

root = Path(__file__).resolve().parent
os.chdir(root)
args = argparse.ArgumentParser()
args.add_argument('--host', action='store_true')
args.add_argument('--sanitize', action='store_true')
args.add_argument('--games', nargs='*', metavar='NAME',
                  help='select stories, or none for just the interpreter')
args.add_argument('--list', action='store_true', help='list available stories')
opts = args.parse_args()
if opts.list:
    print(*DEFAULT, sep='\n')
    for name, (_, version, serial) in catalog().items():
        print(f'{name:20} release {version}, serial {serial.decode()}')
    sys.exit(0)
out = root / 'build'
out.mkdir(exist_ok=True)
names = opts.games if opts.games is not None else DEFAULT
source = 'interpreters/zmachine/zmachine.c'
flags = ['-std=gnu11','-O2','-fwrapv']
def run(*cmd):
    subprocess.run(cmd, check=True)

if opts.host:
    if opts.sanitize:
        flags += ['-g','-fsanitize=address,undefined']
    run(os.getenv('CC','cc'), *flags, source, '-o', out/'zmachine-host')
    sys.exit(0)

kernel = Path(os.getenv('Q9_OS_ROOT','../Q9-OS')).resolve()/'kernel/kernel_arm64'
tools = Path(os.getenv('Q9_TOOLS_ROOT','../Q9-Tools')).resolve()/'ports'
sys.path.insert(0,str(kernel))
from shared_module import build_shared
cc = os.getenv('Q9A_CC','clang')
ld = os.getenv('Q9A_LD','ld.lld')
nm = os.getenv('LLVM_NM') or shutil.which('llvm-nm') or '/opt/homebrew/opt/llvm/bin/llvm-nm'
flags += ['--target=aarch64-none-elf','-mcpu=cortex-a72','-ffreestanding','-fno-builtin',
          '-fno-stack-protector','-fpie','-fvisibility=hidden','-fno-jump-tables',
          '-mgeneral-regs-only','-mstrict-align','-ffixed-x28','-D__Q9_ARM64__=1',
          '-DQ9A_TOOL_NAME="zmachine"','-I'+str(tools/'arm64/include'),
          '-I'+str(tools/'common/include'),'-I'+str(kernel)]
name = out/'name.S'
name.write_text('.section .rodata.module_name,"a"\n.global q9a_module_name\nq9a_module_name:\n.asciz "zmachine"\n')
objects = []
for i, path in enumerate([kernel/'programs/start.S', source, tools/'arm64/start.c',
                          tools/'arm64/runtime.c', name]):
    obj = out/f'part{i}.o'
    run(cc,*flags,'-c',path,'-o',obj)
    objects.append(obj)
elf = out/'zmachine.elf'
run(ld,'-m','aarch64elf','-static','--emit-relocs','--no-relax','-T',
    kernel/'programs/shared_program.ld','-o',elf,*objects)
symbols = subprocess.check_output([nm,'-n',elf],text=True).splitlines()
offset = next(int(row.split()[0],16) for row in symbols if row.endswith(' q9a_module_name'))
module = build_shared(elf.read_bytes(),offset,stack_size=32768)
dest = out/'DD/CMDS/zmachine'
dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_bytes(module)
dest.chmod(0o755)
stage(names)
print(f'{dest}: {len(module)} bytes')
