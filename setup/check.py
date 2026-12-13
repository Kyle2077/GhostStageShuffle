"""Exercise the actual Setup assembly against a disposable clone, no game launch."""
import os, subprocess, tempfile, shutil, sys
from pathlib import Path
from build import d, OUT, EXE, csc
def run():
    d.closed()
    csc("/target:exe","/out:"+str(OUT/"Checks.exe"),"/r:"+str(EXE),"Checks.cs")
    with tempfile.TemporaryDirectory(prefix="GSS-check-") as tmp:
        test=Path(tmp)
        root=test/"临时目录"/"TEKKEN 8"
        bin=root/"Polaris"/"Binaries"/"Win64"
        bin.mkdir(parents=True)
        (root/"GSS-fixture.marker").touch()
        for exe in [EXE,OUT/"Checks.exe"]:
            shutil.copy2(exe,test/exe.name)
        shutil.copyfile(d.BIN/d.EXE,bin/d.EXE)
        start=subprocess.STARTUPINFO()
        start.dwFlags|=subprocess.STARTF_USESHOWWINDOW
        start.wShowWindow=subprocess.SW_HIDE
        child=subprocess.run([test/"Checks.exe",root,d.GAME],cwd=test,creationflags=subprocess.CREATE_NO_WINDOW,
            capture_output=True,startupinfo=start,timeout=90)
        for img in test.glob("*.png"):shutil.copy2(img,OUT/img.name)
        for result in (child.stdout,child.stderr):
            if result: print(result.decode("mbcs",errors="replace").strip())
        if child.returncode:sys.exit(1)
if __name__=="__main__":run()
