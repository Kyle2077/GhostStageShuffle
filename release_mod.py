"""Build a standalone UE4SS add-on. Nothing is written into the game directory."""
import zipfile
import pefile
import runtime as d
from check_game import HEADS
from toolchain import cc, compile_minhook, MH, OUT

VERSION="1.0.0-rc.2"
SRC=d.ROOT/"release"
DIST=d.ROOT/"dist"
ARCHIVE=DIST/f"GhostStageShuffle-{VERSION}-UE4SS.zip"
NATIVE=d.ADDON+"/Scripts/GhostStageShuffle.dll"

def native_header(profile):
    digest=bytes.fromhex(profile["sha256"])
    d.require(len(digest)==32 and profile["build"].isdecimal(),"Invalid executable identity")
    lines=['#define SG_VERSION "'+VERSION+'"','#define SG_BUILD "'+profile["build"]+'"',
           '#define GAME_SHA_BYTES {'+','.join(map(str,digest))+'}']
    keys="SLOT_COPY GHOST_COMMITTED NEXT_BATTLE GHOST_PREPARE GHOST_REPLAY PICKER STAGES VS_OPTIONS CATALOG GAME_STATE OWNER SELECTION".split()
    locations=profile["locations"]
    d.require(set(keys)==set(locations),"Incomplete native profile")
    for key in keys:
        rva=int(locations[key],16)
        d.require(0<rva<2**31,"Invalid location: "+key)
        lines.append(f"#define SG_{key} {rva:#x}")
    for key,signature in HEADS.items():
        lines.append("#define SG_"+key+"_HEAD {"+",".join(map(str,bytes.fromhex(signature)))+"}")
    stages=sorted(map(int,profile["stages"]))
    d.require(stages and min(stages)>=0 and max(stages)<100,"Invalid battle stages")
    lines.append("#define SG_STAGE_CASES "+" ".join(f"case {i}:" for i in stages))
    return "\n".join(lines)+"\n"

def compile_mod(folder,test=False):
    obj=compile_minhook()
    work=OUT/("portable-test" if test else "portable")
    work.mkdir(exist_ok=True)
    (work/"local.h").write_text(native_header(d.PROFILE),encoding="ascii")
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
    if (d.BIN/d.EXE).is_file():
        from check_game import inspect
        d.require(inspect()==d.PROFILE,"Review check_game.py --candidate before building for a changed game")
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
            z.writestr(name,render_notes(SRC/name))
    d.require(unpack()==files,"Archive verification failed")
    ARCHIVE.with_suffix(".sha256").write_text(d.filehash(ARCHIVE)+"  "+ARCHIVE.name+"\n",encoding="ascii")
    print(ARCHIVE)


def render_notes(path):
    return path.read_text(encoding="utf8").replace("{{VERSION}}",VERSION).replace("{{BUILD}}",d.BUILD)


if __name__=="__main__":
    pack()
