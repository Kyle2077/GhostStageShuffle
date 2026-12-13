"""Assemble local verified files only. No network, game assets or saved data."""
from pathlib import Path
import json, os, sys, zipfile, subprocess
from PIL import Image, ImageDraw
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import release_mod as release
import runtime as d
CSC=Path(os.environ["WINDIR"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"
OUT=HERE/"build"
EXE=release.DIST/f"GhostStageShuffle-{release.VERSION}-Setup-x64.exe"

def icon():
    icon=Image.new("RGBA",(256,256),(0,0,0,0))
    pen=ImageDraw.Draw(icon)
    pen.rounded_rectangle((4,4,251,251),radius=57,fill="#50DFC0")
    for shape in [
        [(42,77),(77,77),(104,102),(84,122),(65,104),(42,104)],
        [(42,153),(69,153),(145,77),(167,77),(167,51),(218,91),(167,131),(167,105),(156,105),(80,181),(42,181)],
        [(110,152),(130,132),(152,154),(167,154),(167,128),(218,168),(167,208),(167,182),(141,182)]]:
        pen.polygon(shape,fill="#102439")
    icon.save(OUT/"logo.ico",sizes=[(n,n) for n in (16,24,32,48,64,128,256)],bitmap_format="bmp")
    icon.save(OUT/"logo.png")

def csc(*args):
    subprocess.run([str(CSC),"/nologo","/platform:x64","/codepage:65001","/optimize+","/debug-","/warnaserror+",
                    "/r:System.Core.dll","/r:System.Windows.Forms.dll","/r:System.Drawing.dll","/r:System.IO.Compression.dll",
                    *(str(a).replace("build/","build\\") for a in args)],cwd=HERE,check=True)

def payload():
    if d.filehash(release.ARCHIVE)!=release.ARCHIVE.with_suffix(".sha256").read_text().split()[0]:
        raise RuntimeError("Add-on hash mismatch")
    files=d.loader_files()
    d.validate_runtime(files)
    files[d.MODS]=b"GhostStageShuffle : 1\r\n"
    files.update(release.unpack())
    allowed={d.PROXY,d.DLL,d.INI,d.MODS,d.LICENSE}|d.ADDON_FILES
    assert allowed==files.keys() and len(allowed)==9
    return files

def build():
    OUT.mkdir(exist_ok=True)
    icon()
    files=payload()
    archive=OUT/"files.zip"
    with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,buf in sorted(files.items()):
            z.writestr(name,buf)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and all(z.read(k)==v for k,v in files.items())
    code='using System.Collections.Generic;\nnamespace Shuffle {internal static class Bundle {\n'
    code+='public const string Game="'+d.GAME_SHA+'", Build="'+d.BUILD+'", Version="'+release.VERSION+'", Archive="'+d.filehash(archive)+'";\n'
    code+='public static readonly Dictionary<string,string> Hashes=new Dictionary<string,string>{\n'
    for name,buf in sorted(files.items()):
        code+='{"'+name+'","'+d.digest(buf)+'"},\n'
    (OUT/"Bundle.cs").write_text(code+'};}}\n',encoding="utf8")
    for lang in ["zh","en"]:
        headings=(HERE/(lang+".txt")).read_text(encoding="utf8")
        for name,license in [("UE4SS 4.0.0",d.LICENSE),("MinHook 1.3.4",d.ADDON+"/MinHook-LICENSE.txt")]:
            headings+="\n\n"+name+"\n\n"+files[license].decode("utf-8-sig").replace("\r","")
        (OUT/(lang+".txt")).write_text(headings,encoding="utf8")
    csc("/target:winexe","/win32manifest:setup.manifest","/win32icon:build/logo.ico",
        "/resource:build/logo.png,logo.png","/resource:build/files.zip,files.zip",
        "/resource:build/zh.txt,zh.txt","/resource:build/en.txt,en.txt","/out:"+str(EXE),
        "build/Bundle.cs","Install.cs","Main.cs")
    content=EXE.read_bytes()
    for token in [str(d.ROOT),str(d.GAME),'SaveGames','session.once','steam-test.txt']:
        assert all(token.encode(enc) not in content for enc in ("utf-8","utf-16le")), token
    EXE.with_suffix(".sha256").write_text(d.filehash(EXE)+"  "+EXE.name+"\n",encoding="ascii")
    print(EXE.name,EXE.stat().st_size,"bytes",d.filehash(EXE))
if __name__=="__main__":build()
