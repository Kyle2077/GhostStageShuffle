"""End-to-end MSI tests. Only target a disposable game fixture, never the Steam folder."""
import os, shutil, tempfile, sys, subprocess, winreg
from pathlib import Path
from package_msi import m,ct,MSI,WORK,PRODUCT,d,payload,REG
api=ct.WinDLL("msi")
api.MsiSetInternalUI(2,None)
files=payload()
def installed():
    return api.MsiQueryProductStateW(PRODUCT)==5
def previous():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,REG) as k:
        return Path(winreg.QueryValueEx(k,"Path")[0])
def query():
    assert not installed(),"MSI already installed, refusing to touch it"
    db=m.OpenDatabase(str(MSI),m.MSIDBOPEN_READONLY)
    view=db.OpenView("SELECT * FROM File")
    view.Execute(None)
    rows=list(iter(view.Fetch,None))
    assert len(rows)==9 and sum(x.GetInteger(4) for x in rows)==sum(map(len,files.values()))
    view.Close()
    view=db.OpenView("SELECT Text FROM Control WHERE Dialog_='StartDlg' AND Control='Go'")
    view.Execute(None)
    text=view.Fetch().GetString(1)
    assert "安装" in text,text
    view.Close()
    db.Close()
    print("PASS embedded file table and Chinese labels")
    h=ct.c_uint()
    assert not api.MsiOpenPackageW(str(MSI),ct.byref(h))
    try:
        for name in ["AppSearch","FromSteam"]:
            assert not api.MsiDoActionW(h,name)
        s=ct.create_unicode_buffer(1024)
        assert not api.MsiGetPropertyW(h,"GAMEFOLDER",s,ct.byref(ct.c_uint(1024)))
        if not s.value:
            assert not api.MsiDoActionW(h,"FromSteam32")
            assert not api.MsiGetPropertyW(h,"GAMEFOLDER",s,ct.byref(ct.c_uint(1024)))
        assert Path(s.value)==d.GAME,s.value
        print("PASS automatic Steam detection",s.value)
        assert not api.MsiDoActionW(h,"CheckGame")
        assert not api.MsiGetPropertyW(h,"GssProblem",s,ct.byref(ct.c_uint(1024)))
        if (d.BIN/d.ADDON/"Scripts/main.lua").is_file():
            assert "Ghost Stage Shuffle" in s.value,s.value
        else:
            assert not s.value,s.value
        print("PASS Steam folder preflight (read only)")
    finally:api.MsiCloseHandle(h)

def run():
    d.closed()
    query()
    root=Path(tempfile.mkdtemp(prefix="GSS-msi-"))/"游戏测试"/"TEKKEN 8"
    folder=root/"Polaris"/"Binaries"/"Win64"
    assert root.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve()) and not root.is_relative_to(d.GAME)
    folder.mkdir(parents=True)
    game=folder/d.EXE
    shutil.copyfile(d.BIN/d.EXE,game)
    print("Sandbox",root,flush=True)
    def action(tag,mode="/i",fail=False):
        log=WORK/(tag+".log")
        args=["msiexec.exe",mode,str(MSI) if mode=="/i" else PRODUCT,"/qn","/norestart","/L*v",str(log)]
        if mode=="/i":
            assert not installed()
            args=subprocess.list2cmdline(args)+' GAMEFOLDER="'+str(root)+'"'
        else:
            assert installed() and previous()==root
        result=subprocess.run(args,cwd=MSI.parent,timeout=100,creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode!=(1603 if fail else 0):
            print("FAIL",tag,result.returncode,log)
            raise RuntimeError(tag)
        assert installed()==(not fail and mode!="/x"),tag
        if installed():assert previous()==root
        print("PASS",tag,flush=True)
    def verify():
        for k,data in files.items():assert (folder/k).read_bytes()==data,k
        print("PASS all nine files match tested build",flush=True)
    try:
        action("clean")
        verify()
        lua=folder/d.ADDON/"Scripts/main.lua"
        lua.unlink()
        action("repair","/fomus")
        verify()
        action("remove","/x")
        assert not any((folder/k).exists() for k in files)
        print("PASS clean removal")
        proxy=folder/d.PROXY
        proxy.write_bytes(b"different loader")
        action("conflict",fail=True)
        assert proxy.read_bytes()==b"different loader"
        proxy.unlink()
        with game.open("ab") as f:f.write(b"update")
        action("version",fail=True)
        shutil.copyfile(d.BIN/d.EXE,game)
        oldlog=folder/"ue4ss/UE4SS.log"
        oldlog.parent.mkdir(exist_ok=True)
        oldlog.write_bytes(b"old log")
        action("reinstall")
        verify()
        other=folder/"ue4ss/Mods/AnotherMod/enabled.txt"
        other.parent.mkdir()
        other.write_bytes(b"other")
        (folder/d.MODS).write_bytes(b"GhostStageShuffle : 1\r\nAnotherMod : 1\r\n")
        lua.unlink()
        action("sharedRepair","/fomus")
        assert lua.exists() and b"AnotherMod" in (folder/d.MODS).read_bytes()
        with game.open("ab") as f:f.write(b"updated")
        action("keepShared","/x")
        shutil.copyfile(d.BIN/d.EXE,game)
        assert all((folder/k).exists()==(k not in d.ADDON_FILES) for k in files)
        assert other.read_bytes()==b"other" and oldlog.read_bytes()==b"old log"
        print("PASS shared loader, log and other mod retained")
        ini=folder/d.INI
        ini.write_bytes(b"custom settings")
        action("reuse")
        assert ini.read_bytes()==b"custom settings" and lua.exists()
        lua.write_bytes(b"custom script")
        action("preserve","/x")
        assert ini.read_bytes()==b"custom settings" and lua.read_bytes()==b"custom script"
        assert (folder/d.DLL).exists() and proxy.exists()
        print("PASS user edits and existing runtime retained")
    finally:
        if installed() and previous()==root:action("cleanup","/x")
        if not installed() and root.parent.parent.name.startswith("GSS-msi-"):
            shutil.rmtree(root.parent.parent)
    assert not installed()
if __name__=="__main__":run()
