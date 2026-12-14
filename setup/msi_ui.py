"""Native Windows Installer UI, bilingual in a single package."""
import msilib as m
from build import d, release

def dialogs(db):
    m.add_data(db,"TextStyle",[
        ("Normal","Microsoft YaHei UI",9,0x3E2B19,0),("Title","Segoe UI",16,0x382515,1),
        ("Strong","Microsoft YaHei UI",10,0x655B00,1),("Muted","Microsoft YaHei UI",8,0x665648,0)])
    def window(name,first,default,cancel,height=235,width=410,attr=3):
        return m.Dialog(db,name,50,50,width,height,attr,"Ghost Stage Shuffle   |   TEKKEN 8",first,default,cancel)
    def title(w):
        w.text("Brand",16,10,382,23,3,r"{\Title}Ghost Stage Shuffle")
        w.text("Tag",17,36,382,14,3,r"{\Muted}TEKKEN 8    /    SUPER GHOST BATTLE     |     "+release.VERSION+"     |     Steam "+d.BUILD)
        w.line("Divider",0,55,410,1)
    def button(w,name,x,label,nxt,width=86,y=201):
        return w.pushbutton(name,x,y,width,23,3,label,nxt)
    def end(b,what="Return"):
        b.event("EndDialog",what,"1",1)
    w=window("ManageDlg","Repair","Repair","Cancel")
    title(w)
    w.text("Installed",17,72,376,18,3,r"{\Strong}已安装    /    Installed")
    w.text("Path",17,96,376,31,3,"[PREVIOUSPATH]")
    w.text("Info",17,135,376,20,3,"卸载时将保留共用的 UE4SS 和其他 Mod。")
    w.text("En",17,157,376,18,3,r"{\Muted}Uninstall keeps shared UE4SS files and other mods.")
    w.line("Footer",0,190,410,1)
    end(button(w,"Cancel",17,"取消 / Cancel","Repair"),"Exit")
    b=button(w,"Repair",214,"修复 / Repair","Remove")
    b.event("[REINSTALL]","ALL","1",1)
    b.event("[REINSTALLMODE]","omus","1",2)
    b.event("EndDialog","Return","1",3)
    b=button(w,"Remove",307,"卸载 / Remove","Cancel")
    b.event("[REMOVE]","ALL","1",1)
    b.event("EndDialog","Return","1",2)
    w=window("ProgressDlg","Status",None,None,128,410,1)
    title(w)
    w.text("Status",17,72,375,19,3,r"{\Strong}正在处理，请稍候    /    Please wait")
    bar=w.control("Progress","ProgressBar",17,100,375,11,65537,None,None,None,None)
    bar.mapping("SetProgress","Progress")
    for name,zh,en in [
        ("DoneDlg","操作完成","Completed successfully"),
        ("FailedDlg","操作未完成，请检查游戏目录和文件权限。","Check the game folder and write permissions.")]:
        w=window(name,"Finish","Finish","Finish",175)
        title(w)
        w.text("Info",17,72,376,20,3,r"{\Strong}"+zh)
        w.text("En",17,97,376,18,3,en)
        w.line("Footer",0,129,410,1)
        end(button(w,"Finish",307,"关闭 / Close","Finish",86,140))
