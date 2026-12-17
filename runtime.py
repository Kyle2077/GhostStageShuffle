"""Shared build inputs for the add-on, compatibility checks and installers."""
from pathlib import Path
import hashlib, json, os, re, subprocess, zipfile, winreg

def find_game():
    if os.getenv("TEKKEN8_DIR"):
        return Path(os.environ["TEKKEN8_DIR"]).resolve()
    key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Steam App 1778820"
    for view in (winreg.KEY_WOW64_64KEY,winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,key,0,winreg.KEY_READ | view) as k:
                return Path(winreg.QueryValueEx(k,"InstallLocation")[0])
        except OSError:
            continue
    return ROOT/"TEKKEN 8"

ROOT = Path(__file__).resolve().parent
GAME = find_game()
BIN = GAME / "Polaris/Binaries/Win64"
EXE = "Polaris-Win64-Shipping.exe"
PROFILE = json.loads((ROOT/"game_build.json").read_text(encoding="ascii"))
BUILD = PROFILE["build"]
GAME_SHA = PROFILE["sha256"]
ZIP_SHA = "251ad0d1381a241750e036f5918cbf2b5d7ec58ebc608cb2dd09d459d0c81e45"
ZIP = ROOT / "UE4SS_v4.0.0.zip"
DLL="ue4ss/UE4SS.dll"
INI="ue4ss/UE4SS-settings.ini"
MODS="ue4ss/Mods/mods.txt"
LICENSE="ue4ss/LICENSE"
PROXY = "dwmapi.dll"
ADDON = "ue4ss/Mods/GhostStageShuffle"
ADDON_FILES = {ADDON+"/"+rel for rel in ("enabled.txt","Scripts/main.lua","Scripts/GhostStageShuffle.dll","MinHook-LICENSE.txt")}
def require(cond, msg):
    if not cond:
        raise SystemExit(msg)
def digest(data):
    return hashlib.sha256(data).hexdigest()
def filehash(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
def closed():
    tasks = subprocess.check_output(["tasklist","/fo","csv","/nh"]).lower()
    require(b"polaris-win64-shipping" not in tasks and b"tekken 8.exe" not in tasks,"Close game first")
    require((BIN/EXE).is_file() and filehash(BIN/EXE)==GAME_SHA,"Tests require the supported game build. Check TEKKEN8_DIR.")

def loader_files():
    require(ZIP.is_file() and filehash(ZIP)==ZIP_SHA,"Expected UE4SS_v4.0.0.zip in the project root. Check its SHA-256.")
    with zipfile.ZipFile(ZIP) as z:
        ini=z.read(INI).decode("utf-8-sig")
        # Keep the game thread dispatcher. No map, actor, UI or script listeners.
        disabled=[x for x in re.findall(r"(?m)^(Hook\w+) *=",ini)
                  if x not in ("HookEngineTick","HookUObjectProcessEvent")]
        for option in disabled+["GuiConsoleEnabled","EnableHotReloadSystem","EnableAutoReloadingLuaMods","EnableDumping","UseCache","LoadAllAssetsBeforeDumpingObjects","LoadAllAssetsBeforeGeneratingCXXHeaders"]:
            ini,n=re.subn(r"(?m)^"+option+r" *= *[01]",option+" = 0",ini)
            require(n==1,"Unexpected loader config: "+option)
        files={DLL:z.read(DLL),INI:ini.encode(),LICENSE:z.read(LICENSE),
               MODS:b"; No sample mods\r\n"}
        files[PROXY]=z.read(PROXY)
        return files
def validate_runtime(files):
    require(digest(files[DLL])=="3843d81a8280096b0de3c750eebf15507e374c250dc551cbf07e7be7acc1e2ba" and
            digest(files[PROXY])=="21fafb3e49958e2b16721d57d5c1af3efcaaae6d91a430bb6124a67e80f5fb42",
            "Unknown loader or proxy")
