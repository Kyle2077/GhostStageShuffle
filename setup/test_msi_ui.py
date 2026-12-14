"""Exercise only this package's native MSI dialogs via a dedicated test process."""
from test_msi import *
from ctypes import wintypes as w
from build import Image
import time
u,g=ct.WinDLL("user32"),ct.WinDLL("gdi32")
u.SetProcessDPIAware()
u.GetWindowDC.restype=g.CreateCompatibleDC.restype=g.CreateCompatibleBitmap.restype=g.SelectObject.restype=ct.c_void_p
cb=ct.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
caption="Ghost Stage Shuffle   |   TEKKEN 8"
def text_of(control):
    buf=ct.create_unicode_buffer(1024)
    u.SendMessageW(control,13,len(buf),buf)
    return buf.value

def windows(parent=None):
    out=[]
    @cb
    def add(hwnd,_):
        pid=w.DWORD()
        u.GetWindowThreadProcessId(hwnd,ct.byref(pid))
        if u.IsWindowVisible(hwnd):
            buf=ct.create_unicode_buffer(500)
            cls=ct.create_unicode_buffer(128)
            u.GetClassNameW(hwnd,cls,128)
            if parent:
                if cls.value.lower() not in ("button","edit","richedit20w","static"):return 1
                u.SendMessageW(hwnd,13,500,buf)
            else:
                u.GetWindowTextW(hwnd,buf,500)
                # The UI action runs in a separate Windows Installer host.
                if pid.value!=child.pid and not (cls.value=="#32770" and buf.value==caption and u.GetDlgItem(hwnd,1001)):return 1
            out.append((hwnd,cls.value,buf.value))
        return 1
    if parent:u.EnumChildWindows(parent,add,0)
    else:u.EnumWindows(add,0)
    return out
def capture(hwnd,name):
    rect=w.RECT()
    u.GetWindowRect(hwnd,ct.byref(rect))
    x,y=rect.right-rect.left,rect.bottom-rect.top
    dc=ct.c_void_p(u.GetWindowDC(hwnd))
    mem=ct.c_void_p(g.CreateCompatibleDC(dc))
    bm=ct.c_void_p(g.CreateCompatibleBitmap(dc,x,y))
    prev=ct.c_void_p(g.SelectObject(mem,bm))
    u.PrintWindow(hwnd,mem,2)
    g.SelectObject(mem,prev)
    bmi=(ct.c_int*12)(40,x,-y,1|(32<<16))
    buf=ct.create_string_buffer(x*y*4)
    if g.GetDIBits(mem,bm,0,y,buf,ct.byref(bmi),0):
        Image.frombytes("RGB",(x,y),buf.raw,"raw","BGRX").save(WORK/(name+".png"))
    g.DeleteObject(bm);g.DeleteDC(mem);u.ReleaseDC(hwnd,dc)
def choose(owner,target=None):
    u.PostMessageW(u.GetDlgItem(owner,1002),0xf5,0,0)
    picker=0
    for _ in range(100):
        time.sleep(.05)
        picker=u.GetWindow(owner,6) # GW_ENABLEDPOPUP
        if picker and picker!=owner and u.GetWindow(picker,4)==owner and u.GetDlgItem(picker,1):break
    else:raise AssertionError("Folder picker did not open")
    try:
        time.sleep(.25)
        if target is not None:
            edit=next(i for i,c,s in windows(picker) if c.lower()=="edit")
            u.SendMessageW(edit,12,0,str(target))
        u.PostMessageW(u.GetDlgItem(picker,1 if target is not None else 2),0xf5,0,0)
        for _ in range(100):
            if not u.IsWindow(picker) and u.IsWindowEnabled(owner):return
            time.sleep(.05)
        raise AssertionError("Folder picker did not return")
    finally:
        if u.IsWindow(picker):u.PostMessageW(picker,16,0,0)

def exercise_folder(hwnd,root):
    edit,go=u.GetDlgItem(hwnd,1001),u.GetDlgItem(hwnd,1)
    assert edit and go
    try:
        if root is None:
            assert Path(text_of(edit))==d.GAME and u.IsWindowEnabled(go)
            print("PASS detected Steam path displayed",flush=True)
            return
        for value in ("","   ",str(root.parent),""):
            u.SendMessageW(edit,12,0,value)
            assert bool(u.IsWindowEnabled(go))==bool(value.strip()),value
        print("PASS live Install enable/disable on type and clear",flush=True)
        time.sleep(.4) # Let Windows finish painting the disabled button for the screenshot.
        capture(hwnd,"empty")
        choose(hwnd,root)
        assert text_of(edit)==str(root) and u.IsWindowEnabled(go),text_of(edit)
        time.sleep(.4)
        capture(hwnd,"chosen")
        choose(hwnd)
        assert text_of(edit)==str(root) and u.IsWindowEnabled(go)
        print("PASS Browse changes visible target immediately and Cancel preserves it",flush=True)
    except BaseException:
        u.PostMessageW(hwnd,16,0,0)
        child.wait(12)
        raise

def do_ui(mode,root,package=MSI):
    global child
    if mode in ("detect","missing"):assert not installed()
    elif mode!="install":assert installed() and previous()==root
    cmd=subprocess.list2cmdline(["msiexec.exe","/i",str(package),"/L*v",str(WORK/("ui-"+mode+".log"))])
    if mode=="install":cmd+=' GAMEFOLDER="'+str(root.parent)+'"'
    assert not u.FindWindowW("#32770",caption)
    child=subprocess.Popen(cmd,cwd=MSI.parent)
    done=False
    deadline=time.monotonic()+50
    prev=None
    while child.poll() is None and time.monotonic()<deadline:
        time.sleep(.12)
        for hwnd,cls,name in windows():
            if not name or not u.IsWindowEnabled(hwnd):continue
            items=windows(hwnd)
            if not items:continue
            buttons={s.split("/")[-1].strip():i for i,c,s in items if c.lower()=="button"}
            marker=(hwnd,tuple(buttons))
            if marker==prev:continue
            prev=marker
            print(name,buttons,flush=True)
            if "Ghost Stage Shuffle" not in name or not buttons:continue
            time.sleep(.1)
            capture(hwnd,mode+("-done" if done else ""))
            if not done and mode in ("detect","install"):
                exercise_folder(hwnd,root)
            if mode=="missing":
                assert not text_of(u.GetDlgItem(hwnd,1001)) and not u.IsWindowEnabled(u.GetDlgItem(hwnd,1))
                print("PASS missing Steam path starts empty with Install disabled",flush=True)
                label="Cancel"
            elif mode=="detect":
                label="Cancel"
            else:label="Close" if done else mode.capitalize()
            if label in buttons:
                if label=="Install":
                    assert text_of(u.GetDlgItem(hwnd,1001))==str(root)
                u.PostMessageW(buttons[label],0xf5,0,0)
                done=True
            else:
                print(items,flush=True)
                u.PostMessageW(hwnd,16,0,0)
    if child.poll() is None:
        for h,c,s in windows():
            if "Ghost Stage Shuffle" in s:u.PostMessageW(h,16,0,0)
    assert child.wait(6)==(1602 if mode in ("detect","missing") else 0) and done,mode
    print("PASS GUI",mode,flush=True)
def run_ui():
    d.closed()
    assert not installed()
    do_ui("detect",None)
    assert not installed()
    with tempfile.TemporaryDirectory(prefix="GSS-msi-ui-") as tmp:
        # Use an isolated copy pointing to absent registry keys. Never edit Steam.
        test_package=Path(tmp)/"no-steam.msi"
        shutil.copyfile(MSI,test_package)
        db=m.OpenDatabase(str(test_package),m.MSIDBOPEN_TRANSACT)
        for key in ("STEAMPATHLoc","STEAM32Loc"):
            view=db.OpenView(f"UPDATE `RegLocator` SET `Key`='SOFTWARE\\GssAbsentSteamFixture' WHERE `Signature_`='{key}'")
            view.Execute(None)
            view.Close()
            del view
        db.Commit()
        db.Close()
        del db
        do_ui("missing",None,test_package)
        assert not installed()
        root=Path(tmp)/"安装 测试"/"TEKKEN 8"
        folder=root/"Polaris/Binaries/Win64"
        folder.mkdir(parents=True)
        shutil.copyfile(d.BIN/d.EXE,folder/d.EXE)
        try:
            do_ui("install",root)
            assert installed() and previous()==root
            lua=folder/d.ADDON/"Scripts/main.lua"
            lua.unlink()
            do_ui("repair",root)
            assert lua.exists()
            do_ui("remove",root)
            assert not installed() and not any((folder/k).exists() for k in files)
        finally:
            if installed() and previous()==root:
                subprocess.run(["msiexec.exe","/x",PRODUCT,"/qn","/norestart"],check=True,timeout=60)
if __name__=="__main__":run_ui()
