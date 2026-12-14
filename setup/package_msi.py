"""Build a per-user x64 Windows Installer package with an embedded cabinet (Python 3.12)."""
import ctypes as ct, os, subprocess, uuid, warnings
from pathlib import Path
warnings.filterwarnings("ignore",category=DeprecationWarning,module=__name__)
import msilib as m
from msilib import schema, sequence
from build import d, release, OUT, HERE, payload, icon
from toolchain import ZIG
from msi_ui import dialogs
WORK=OUT/"msi"
NAME="Ghost Stage Shuffle"
INSTALLER=release.VERSION+"-msi.2"
MSI=release.DIST/f"GhostStageShuffle-{INSTALLER}-x64.msi"
VERSION=release.VERSION.split("-")[0] # ProductVersion only accepts the numeric part
def guid(s):
    return "{"+str(uuid.uuid5(uuid.NAMESPACE_URL,"urn:ghost-stage-shuffle:win64:"+s)).upper()+"}"
PRODUCT=guid("version:"+release.VERSION)
UPGRADE=guid("upgrade")
REG=r"Software\GhostStageShuffle\Installer"
STEAM=r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Steam App 1778820"
DIRS=[("GssRoot","TARGETDIR","."),("PolarisDir","GssRoot","Polaris"),("BinariesDir","PolarisDir","Binaries"),
      ("WinDirGss","BinariesDir","Win64"),("UeDir","WinDirGss","ue4ss"),("ModsDir","UeDir","Mods"),
      ("PluginDir","ModsDir","GHOSTS~1|GhostStageShuffle"),("ScriptDir","PluginDir","Scripts")]
FOLDERS={"":"WinDirGss","ue4ss":"UeDir","ue4ss/Mods":"ModsDir",d.ADDON:"PluginDir",d.ADDON+"/Scripts":"ScriptDir"}
def manifest(files):
    def arr(sha):return "{"+",".join(map(str,bytes.fromhex(sha)))+"}"
    lines=[f'#define GSS_BUILD L"{d.BUILD}"',f'#define GSS_VERSION L"{INSTALLER}"',
           f"static const unsigned char gameHash[32]={arr(d.GAME_SHA)};",
           "static const struct {LPCWSTR key,path;int loader;unsigned char sha[32];} files[]={"]
    for n,(path,data) in enumerate(files.items()):
        for key,name in [(d.PROXY,"PROXY"),(d.DLL,"RUNTIME"),(d.INI,"SETTINGS"),(d.MODS,"MODLIST")]:
            if key==path: lines.append(f"#define {name} {n}")
        dest=path.replace("/",r"\\")
        lines.append('{L"F%d",L"%s",%d,%s},'%(n,dest,path not in d.ADDON_FILES,arr(d.digest(data))))
    (WORK/"manifest.h").write_text("\n".join(lines+["};"]),encoding="ascii")
    subprocess.run([ZIG,"rc","/fo","folder.res",HERE/"folder.rc"],cwd=WORK,check=True)
    subprocess.run([ZIG,"cc","-Os","-shared","-s","-Wall","-Wextra","-Werror","-I.",HERE/"msi_guard.c","folder.res",
                    "-lmsi","-lbcrypt","-lshell32","-lole32","-luser32","-lgdi32","-o","Guard.dll"],cwd=WORK,check=True)

def dbnew(path):
    # Set code page before adding strings. MSI's summary code page alone doesn't set it.
    api=ct.WinDLL("msi")
    h=ct.c_uint()
    (WORK/"cp.idt").write_bytes(b"\r\n\r\n936\t_ForceCodepage\r\n")
    assert not api.MsiOpenDatabaseW(str(path),ct.c_void_p(3),ct.byref(h))
    try:
        assert not api.MsiDatabaseImportW(h,str(WORK),"cp.idt")
        assert not api.MsiDatabaseCommit(h)
    finally:api.MsiCloseHandle(h)
    db=m.OpenDatabase(str(path),m.MSIDBOPEN_TRANSACT)
    for t in schema.tables:t.create(db)
    m.add_data(db,"_Validation",schema._Validation_records)
    si=db.GetSummaryInformation(20)
    for prop,val in [(m.PID_TITLE,"Installation Database"),(m.PID_AUTHOR,NAME),(m.PID_SUBJECT,NAME),
                     (m.PID_CODEPAGE,936),(m.PID_TEMPLATE,"x64;2052"),(m.PID_REVNUMBER,m.gen_uuid()),
                     (m.PID_WORDCOUNT,10),(m.PID_PAGECOUNT,500),(m.PID_APPNAME,"Ghost Stage Shuffle MSI")]:
        si.SetProperty(prop,val)
    si.Persist()
    return db

def author(db,files):
    def add(t,*rows):m.add_data(db,t,rows)
    add("Property",("ProductName",NAME+" ("+release.VERSION+")"),("Manufacturer",NAME),("ProductCode",PRODUCT),
        ("ProductLanguage","2052"),("ProductVersion",VERSION),("UpgradeCode",UPGRADE),
        ("ARPCOMMENTS","TEKKEN 8  /  Super Ghost Battle  /  "+release.VERSION),("ARPPRODUCTICON","Shuffle.ico"),
        ("DefaultUIFont","Normal"),("INSTALLLEVEL","1"),("SecureCustomProperties","PREVIOUSPATH;PREVIOUSLOADER;GAMEFOLDER;STEAMPATH;STEAM32"),
        ("REBOOT","ReallySuppress"))
    add("Icon",("Shuffle.ico",m.Binary(str(OUT/"logo.ico"))))
    add("Binary",("Guard",m.Binary(str(WORK/"Guard.dll"))))
    add("Directory",("TARGETDIR",None,"SourceDir"),*DIRS)
    add("Feature",("Shuffle",None,NAME,"Super Ghost Battle",1,1,"GssRoot",8))
    for prop,root,key,name,kind in [("STEAMPATH",2,STEAM,"InstallLocation",18),("STEAM32",2,STEAM,"InstallLocation",2),
                            ("PREVIOUSPATH",1,REG,"Path",18),("PREVIOUSLOADER",1,REG,"Loader",18)]:
        add("RegLocator",(prop+"Loc",root,key,name,kind))
        add("AppSearch",(prop,prop+"Loc"))
    add("CustomAction",("FromSteam",51,"GAMEFOLDER","[STEAMPATH]"),("FromSteam32",51,"GAMEFOLDER","[STEAM32]"),
        *[(fn,1,"Guard",fn) for fn in ["ChooseGame","PrepareGame","VerifyGame"]])
    add("LaunchCondition",("VersionNT64","Windows x64 is required."))
    # Component key paths are HKCU records. Each file has exactly one owner.
    cab=m.CAB("Shuffle.cab")
    short={"GhostStageShuffle.dll":"GHOSTS~1.DLL","MinHook-LICENSE.txt":"MINHOO~1.TXT","UE4SS-settings.ini":"UE4SS-~1.INI"}
    for n,(rel,data) in enumerate(files.items()):
        key="F"+str(n)
        comp="C"+str(n)
        dest,_,filename=rel.rpartition("/")
        path=WORK/key
        path.write_bytes(data)
        ix,_=cab.append(str(path),filename,key)
        alias=(short[filename]+"|" if filename in short else "")+filename
        add("Component",(comp,guid(rel),FOLDERS[dest],260,None if rel in d.ADDON_FILES else "GssLoader","R"+key))
        add("FeatureComponents",("Shuffle",comp))
        add("Registry",("R"+key,1,REG,"Path" if rel==release.NATIVE else "Loader" if rel==d.DLL else key,
                        "[GssRoot]" if rel==release.NATIVE else "1",comp))
        add("File",(key,comp,alias,len(data),None,None,512,ix))
    cab.commit(db)
    both=[("LaunchConditions",None,100),("AppSearch",None,400),
          ("FromSteam","NOT GAMEFOLDER AND STEAMPATH",420),("FromSteam32","NOT GAMEFOLDER AND STEAM32",430)]
    add("InstallUISequence",*both,("ChooseGame","NOT Installed AND UILevel = 5",600),("ManageDlg","Installed AND NOT REMOVE AND NOT REINSTALL",610),
        ("ProgressDlg",None,1100),("ExecuteAction",None,1300),("DoneDlg",None,-1),("FailedDlg",None,-3))
    needed=set("CostInitialize FileCost CostFinalize InstallValidate InstallInitialize AllocateRegistrySpace ProcessComponents UnpublishFeatures RemoveRegistryValues RemoveFiles InstallFiles WriteRegistryValues RegisterUser RegisterProduct PublishFeatures PublishProduct InstallFinalize".split())
    add("InstallExecuteSequence",*both,("PrepareGame",None,700),
        *[(a,c,i) for a,c,i in sequence.InstallExecuteSequence if a in needed],
        ("InstallExecute",None,6500),("VerifyGame",'NOT REMOVE',6550))
    dialogs(db)
    db.Commit()

def build():
    WORK.mkdir(exist_ok=True,parents=True)
    icon()
    files=dict(sorted(payload().items(),key=lambda item:(item[0]==d.PROXY,item[0])))
    manifest(files)
    tmp=WORK/"candidate.msi"
    db=dbnew(tmp)
    try:author(db,files)
    finally:db.Close()
    data=tmp.read_bytes()
    for token in [str(d.ROOT),str(d.GAME),'SaveGames','session.once','steam-test.txt']:
        assert all(token.encode(enc) not in data for enc in ("utf-8","utf-16le")),token
    tmp.replace(MSI)
    checksum=d.filehash(MSI)
    MSI.with_suffix(".msi.sha256").write_text(checksum+"  "+MSI.name+"\n",encoding="ascii")
    print(MSI.name,MSI.stat().st_size,checksum,PRODUCT)
if __name__=="__main__":build()
