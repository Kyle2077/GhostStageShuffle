"""Exercise only this package's native MSI dialogs via a dedicated test process."""
from test_msi import *
from ctypes import wintypes as w
from build import Image
import time
u,g=ct.WinDLL("user32"),ct.WinDLL("gdi32")
u.SetProcessDPIAware()
u.GetWindowDC.restype=g.CreateCompatibleDC.restype=g.CreateCompatibleBitmap.restype=g.SelectObject.restype=ct.c_void_p
cb=ct.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
def windows(parent=None):
    out=[]
    @cb
    def add(hwnd,_):
        pid=w.DWORD()
        u.GetWindowThreadProcessId(hwnd,ct.byref(pid))
        if pid.value==child.pid and u.IsWindowVisible(hwnd):
            buf=ct.create_unicode_buffer(500)
            cls=ct.create_unicode_buffer(128)
            u.GetClassNameW(hwnd,cls,128)
            if parent:u.SendMessageW(hwnd,13,500,buf)
            else:u.GetWindowTextW(hwnd,buf,500)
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
def do_ui(mode,root):
    global child
    if mode=="detect":assert not installed()
    elif mode!="install":assert installed() and previous()==root
    cmd=subprocess.list2cmdline(["msiexec.exe","/i",str(MSI),"/L*v",str(WORK/("ui-"+mode+".log"))])
    if mode=="install":cmd+=' GAMEFOLDER="'+str(root)+'"'
    child=subprocess.Popen(cmd,cwd=MSI.parent)
    done=False
    deadline=time.monotonic()+22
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
            if mode=="detect":
                assert any(Path(s)==d.GAME for _,c,s in items if "edit" in c.lower()),items
                label="Cancel"
            else:label="Close" if done else mode.capitalize()
            if label in buttons:
                if label=="Install":
                    assert any(s==str(root) for _,_,s in items),items
                u.PostMessageW(buttons[label],0xf5,0,0)
                done=True
            else:
                print(items,flush=True)
                u.PostMessageW(hwnd,16,0,0)
    if child.poll() is None:
        for h,c,s in windows():
            if "Ghost Stage Shuffle" in s:u.PostMessageW(h,16,0,0)
    assert child.wait(6)==(1602 if mode=="detect" else 0) and done,mode
    print("PASS GUI",mode,flush=True)
def run_ui():
    d.closed()
    assert not installed()
    do_ui("detect",None)
    assert not installed()
    with tempfile.TemporaryDirectory(prefix="GSS-msi-ui-") as tmp:
        root=Path(tmp)/"TEKKEN 8"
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
