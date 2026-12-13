"""Build a standalone UE4SS add-on. Nothing is written into the game directory."""
import zipfile
import pefile
import runtime as d
from toolchain import cc, compile_minhook, MH, OUT

VERSION="1.0.0-rc.1"
SRC=d.ROOT/"release"
DIST=d.ROOT/"dist"
ARCHIVE=DIST/f"GhostStageShuffle-{VERSION}-UE4SS.zip"
NATIVE=d.ADDON+"/Scripts/GhostStageShuffle.dll"

def compile_mod(folder,test=False):
    obj=compile_minhook()
    work=OUT/("portable-test" if test else "portable")
    work.mkdir(exist_ok=True)
    defines=['#define SG_VERSION "'+VERSION+'"','#define SG_BUILD "'+d.BUILD+'"',
             '#define GAME_SHA_BYTES {'+','.join(map(str,bytes.fromhex(d.GAME_SHA)))+'}']
    (work/"local.h").write_text("\n".join(defines)+"\n",encoding="ascii")
    dll=folder/"GhostStageShuffle.dll"
    cc("-shared","-DSG_PORTABLE","-s","-Wall","-Wextra","-Werror","-I"+str(work),
       d.ROOT/"src"/("fixture.c" if test else "ghost.c"),*obj,"-lbcrypt","-o",dll)
    return dll

def check_artifact(files):
    d.require(set(files)==d.ADDON_FILES,"Unexpected plugin content")
    for data in files.values():
        lower=data.lower()
        for s in [b":\\users\\",b":/users/",b"steamlibrary",b"session.once",
                  b"connection_log",b".codex",b".pdb",b"@@run@@",b"steam_pid",b"registerkeybind"]:
            d.require(s not in lower and s not in lower.replace(b"\0",b""),"Build contains a private or debug reference")
    pe=pefile.PE(data=files[NATIVE],fast_load=True)
    pe.parse_data_directories(directories=[0,1])
    try:
        d.require(pe.FILE_HEADER.Machine==0x8664 and pe.is_dll(),"Expected an x64 module")
        d.require([s.name for s in pe.DIRECTORY_ENTRY_EXPORT.symbols]==[b"StartShuffle"],"Unexpected entry point")
        imports=[s.dll.lower() for s in pe.DIRECTORY_ENTRY_IMPORT]
        d.require(all(n in (b"kernel32.dll",b"bcrypt.dll") or n.startswith(b"api-ms-win-crt-") for n in imports),"Unexpected dependency")
    finally:
        pe.close()

def unpack():
    with zipfile.ZipFile(ARCHIVE) as z:
        d.require(z.testzip() is None and len(z.namelist())==len(d.ADDON_FILES)+2,"Invalid release archive")
        files={p:z.read(p) for p in d.ADDON_FILES}
        d.require(set(z.namelist())==set(files)|{"README.md","使用说明.md"},"Unexpected member")
    check_artifact(files)
    return files

def pack():
    DIST.mkdir(exist_ok=True)
    work=OUT/"package"
    work.mkdir(parents=True,exist_ok=True)
    dll=compile_mod(work)
    files={NATIVE:dll.read_bytes(), d.ADDON+"/Scripts/main.lua":(SRC/"main.lua").read_bytes(),
           d.ADDON+"/enabled.txt":b"",d.ADDON+"/MinHook-LICENSE.txt":(MH/"LICENSE.txt").read_bytes()}
    check_artifact(files)
    with zipfile.ZipFile(ARCHIVE,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,body in sorted(files.items()):
            z.writestr(name,body)
        for name in ("README.md","使用说明.md"):
            z.writestr(name,(SRC/name).read_bytes())
    d.require(unpack()==files,"Archive verification failed")
    ARCHIVE.with_suffix(".sha256").write_text(d.filehash(ARCHIVE)+"  "+ARCHIVE.name+"\n",encoding="ascii")
    print(ARCHIVE)


if __name__=="__main__":
    pack()
