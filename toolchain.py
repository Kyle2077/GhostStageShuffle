"""Windows x64 native build helpers."""
import subprocess
from pathlib import Path
import ziglang
from runtime import ROOT

OUT=ROOT/"build"
ZIG=Path(ziglang.__file__).parent/"zig.exe"
MH=ROOT/"vendor/minhook"
VENDOR=["buffer", "hook","trampoline","hde/hde64"]

def cc(*args):
    subprocess.run([ZIG,"cc","-O2","-DNDEBUG","-I"+str(MH/"include"),*args],cwd=OUT,check=True)
def compile_minhook():
    OUT.mkdir(exist_ok=True)
    if subprocess.check_output([ZIG,"version"],text=True).strip()!="0.14.1":
        raise RuntimeError("Unexpected compiler")
    obj=[]
    for unit in VENDOR:
        path=OUT/(Path(unit).name+".obj")
        cc("-c",MH/("src/"+unit+".c"),"-o",path)
        obj.append(path)
    return obj
