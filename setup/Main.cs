using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Linq;

[assembly:AssemblyTitle("Ghost Stage Shuffle Setup")]
[assembly:AssemblyProduct("Ghost Stage Shuffle")]
[assembly:AssemblyDescription("Offline installer for TEKKEN 8 / Super Ghost Battle")]
[assembly:AssemblyVersion("1.0.0.2")]
[assembly:AssemblyFileVersion("1.0.0.2")]
[assembly:AssemblyInformationalVersion(Shuffle.Bundle.Version)]
namespace Shuffle {
public sealed class Window:Form {
    float factor;
    bool cn=CultureInfo.CurrentUICulture.TwoLetterISOLanguageName=="zh";
    bool busy, edit;
    State state;
    Label caption, hint, info, title, detail, foot;
    TextBox path;
    Button lang,browse,go,remove,license,exit;
    Panel notice,bar;
    Timer debounce=new Timer();
    Color ink=C("#142338"), muted=C("#4A5C72"), white=Color.White, green=C("#00755D");
    static Color C(string hex){return ColorTranslator.FromHtml(hex);}
    string L(string zh,string en){return cn?zh:en;}
    int P(float n){return (int)Math.Round(factor*n);}
    Font Typeface(float n,bool bold) {return new Font("Microsoft YaHei UI",P(n),bold?FontStyle.Bold:FontStyle.Regular,GraphicsUnit.Pixel);}
    T Make<T>(Control parent,int x,int y,int w,int h) where T:Control,new() {
        T t=new T();t.SetBounds(P(x),P(y),P(w),P(h));parent.Controls.Add(t);return t;
    }
    Label TextAt(Control parent,int x,int y,int w,int h,int size,bool bold,Color color) {
        Label l=Make<Label>(parent,x,y,w,h);l.Font=Typeface(size,bold);l.ForeColor=color;
        l.BackColor=Color.Transparent;l.TextAlign=ContentAlignment.MiddleLeft;l.UseMnemonic=false;return l;
    }
    Button Btn(Control parent,int x,int y,int w,int h,Color bg,Color fg,bool border) {
        var b=Make<Button>(parent,x,y,w,h);b.FlatStyle=FlatStyle.Flat;b.ForeColor=fg;b.BackColor=bg;
        b.Font=Typeface(14,true);b.Cursor=Cursors.Hand;b.FlatAppearance.BorderSize=border?1:0;
        b.FlatAppearance.BorderColor=C("#BBC7D5");b.UseVisualStyleBackColor=false;return b;
    }
    public Window(){
        using(var g=Graphics.FromHwnd(IntPtr.Zero))factor=g.DpiX/96f;
        Icon=Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location);
        AutoScaleMode=AutoScaleMode.None;StartPosition=FormStartPosition.CenterScreen;
        FormBorderStyle=FormBorderStyle.FixedSingle;MaximizeBox=false;DoubleBuffered=true;
        ClientSize=new Size(P(674),P(483));BackColor=C("#F6F8FB");
        var header=Make<Panel>(this,0,0,674,110);header.BackColor=ink;
        var logo=Make<PictureBox>(header,28,24,62,62);
        using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("logo.png"))
        using(var picture=Image.FromStream(stream))logo.Image=new Bitmap(picture);
        logo.SizeMode=PictureBoxSizeMode.Zoom;
        var brand=TextAt(header,103,19,450,41,27,true,white);brand.Text="Ghost Stage Shuffle";
        var sub=TextAt(header,105,60,455,25,13,true,C("#8EEAD4"));sub.Text="TEKKEN 8    /    SUPER GHOST BATTLE     ·     v"+Bundle.Version;
        lang=Btn(header,548,34,96,39,C("#283B51"),white,false);
        lang.Click+=delegate {cn=!cn;UpdateView();};
        caption=TextAt(this,28,127,410,26,15,true,ink);
        hint=TextAt(this,425,127,222,26,12,false,muted);hint.TextAlign=ContentAlignment.MiddleRight;
        var input=Make<Panel>(this,30,161,511,42);input.BackColor=C("#BDCAD7");
        var inset=Make<Panel>(input,1,1,509,40);inset.BackColor=white;
        path=Make<TextBox>(inset,11,10,487,25);path.BorderStyle=BorderStyle.None;path.Font=Typeface(14,false);path.ForeColor=ink;
        browse=Btn(this,552,161,92,42,white,ink,true);
        browse.Click+=delegate {
            using(var folder=new FolderBrowserDialog()) {
                folder.Description=L("选择包含 TEKKEN 8.exe 的游戏目录","Choose the game folder containing TEKKEN 8.exe");
                folder.ShowNewFolderButton=false;
                if(Directory.Exists(path.Text)) folder.SelectedPath=path.Text;
                if(folder.ShowDialog(this)==DialogResult.OK) SetPath(folder.SelectedPath);
            }
        };
        notice=Make<Panel>(this,30,223,614,111);notice.BackColor=C("#E9F5F2");
        bar=Make<Panel>(notice,0,0,4,111);
        title=TextAt(notice,16,12,580,29,16,true,green);
        detail=TextAt(notice,16,49,580,55,14,false,ink);
        detail.TextAlign=ContentAlignment.TopLeft;
        info=TextAt(this,28,341,616,27,13,true,ink);
        foot=TextAt(this,28,368,622,29,13,false,muted);
        var bottom=Make<Panel>(this,0,408,674,75);bottom.BackColor=white;
        Make<Panel>(bottom,0,0,674,1).BackColor=C("#DFE5EC");
        license=Btn(bottom,19,17,137,41,white,muted,false);license.TextAlign=ContentAlignment.MiddleLeft;
        license.Click+=delegate { ShowLicenses(); };
        remove=Btn(bottom,253,17,120,41,white,C("#A43143"),false);
        remove.Click+=delegate {ConfirmRemove();};
        exit=Btn(bottom,379,17,104,41,white,ink,true);exit.Click+=delegate{Close();};
        go=Btn(bottom,495,17,149,41,green,white,false);
        go.Click+=delegate {
            if(state!=null && !state.Running && state.Status=="installed" && !edit) Close();
            else Run(edit||state==null?0:1,false);
        };
        debounce.Interval=500;debounce.Tick+=delegate{debounce.Stop();if(!busy) Run(0,false);};
        path.TextChanged+=delegate {
            if(busy)return;edit=true;state=null;UpdateView();debounce.Stop();debounce.Start();
        };
        path.KeyDown+=delegate(object sender,KeyEventArgs e){if(e.KeyCode==Keys.Enter){e.SuppressKeyPress=true;Run(0,false);}};
        FormClosing+=delegate(object sender,FormClosingEventArgs e){if(busy)e.Cancel=true;};
        FormClosed+=delegate {debounce.Dispose();};
        Shown+=delegate{SetPath(Steam.Detect());};
        UpdateView();
    }
    void SetPath(string dir) {
        path.Text=dir;path.SelectionStart=path.TextLength;path.ScrollToCaret();Run(0,false);
    }
    void ShowLicenses(){
        using(var box=new Form()) {
            box.Text=L("说明与许可","Notes and licenses");box.ClientSize=new Size(P(630),P(476));box.StartPosition=FormStartPosition.CenterParent;
            var t=new TextBox { Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Font=Typeface(13,false),Dock=DockStyle.Fill,BackColor=white};
            using(var s=new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream(cn?"zh.txt":"en.txt")))
                t.Text=s.ReadToEnd().Replace("\r","").Replace("\n",Environment.NewLine);
            t.Select(0,0);box.Controls.Add(t);box.ShowDialog(this);
        }
    }
    void ConfirmRemove(){
        if(state==null||!state.CanRemove||busy)return;
        bool own=state.RemoveLoader;
        string ask=own ? L("卸载插件及本安装程序安装的 UE4SS？","Remove the mod and the UE4SS loader installed with it?"):
            L("仅卸载插件，保留原有或其他 Mod 使用的 UE4SS？","Remove the mod and keep the existing or shared UE4SS loader?");
        ask+=Environment.NewLine+L("已修改的文件、存档和日志将保留。","Modified files, saves and logs will be kept.");
        if(MessageBox.Show(this,ask,Text,MessageBoxButtons.OKCancel,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.OK) Run(2,own);
    }
    string action="";
    void Run(int op,bool loader) {
        if(busy)return;
        debounce.Stop();busy=true;edit=false;
        string dir=path.Text;action=op==0?L("正在检查…","Checking…"):op==1?L("正在安装…","Installing…"):L("正在卸载…","Removing…");
        UpdateView();
        Task.Factory.StartNew(delegate {
            if(op==1)return Engine.Install(dir);
            if(op==2)return Engine.Remove(dir,loader);
            return Engine.Inspect(dir);
        }).ContinueWith(task=>BeginInvoke((MethodInvoker)delegate {
            busy=false;
            if(task.IsFaulted){
                var err=task.Exception.GetBaseException();state=null;
                string message=(err is UnauthorizedAccessException)?
                    L("请确认该目录允许写入。若游戏在受保护的目录，可右键以管理员身份运行。","Check folder permissions. For protected folders, run setup as administrator.") : err.Message;
                MessageBox.Show(this,message,Text,MessageBoxButtons.OK,MessageBoxIcon.Warning);
            } else state=task.Result;
            UpdateView();
            if(op==2 && !task.IsFaulted)
                MessageBox.Show(this,L("卸载已完成。存档和日志已保留。","Removed. Saves and logs were preserved."),Text);
        }));
    }
    void UpdateView() {
        Text="Ghost Stage Shuffle  ·  "+L("安装程序","Setup");
        caption.Text=L("TEKKEN 8 游戏目录","TEKKEN 8 game folder");
        hint.Text=L("Steam 版本  ","Steam build  ")+Bundle.Build;
        lang.Text=L("English","简体中文");browse.Text=L("浏览…","Browse…");
        license.Text=L("说明与许可","Licenses");exit.Text=L("关闭","Close");remove.Text=L("卸载","Uninstall");
        info.Text=L("安装后直接启动游戏。更换幽灵时自动随机换场，再战保持原场地。",
            "Launch normally. New ghosts shuffle the stage. Rematches keep it.");
        foot.Text=L("仅供本地超级幽灵战。建议离线使用，不用于联机对战。","For local Super Ghost Battle. Test offline and avoid online matches.");
        path.ReadOnly=busy;browse.Enabled=exit.Enabled=lang.Enabled=!busy;
        remove.Visible=!busy && state!=null && state.CanRemove;remove.Enabled=state!=null&&!state.Running;
        go.Enabled=!busy;go.Text=L("重新检查","Check again");bool warn=false;
        if(busy||edit) {title.Text=busy?action:L("等待检查","Pending check");detail.Text=L("核对游戏版本和现有 Mod 文件。","Checking game compatibility and existing mods.");go.Text=title.Text;go.Enabled=false;}
        else if(state==null || state.Status=="invalid") {
            title.Text=L("请选择游戏目录","Choose your game folder");
            detail.Text=L("选择包含 TEKKEN 8.exe 的文件夹，也可以直接粘贴游戏路径。","Browse to the folder containing TEKKEN 8.exe or paste its path above.");
        } else if(state.Running) {
            warn=true;title.Text=L("游戏正在运行","Game is running");
            detail.Text=L("请退出《铁拳8》，然后点击「重新检查」。","Exit TEKKEN 8, then select Check again.");
        } else if(state.Status=="version"){
            warn=true;title.Text=L("游戏版本不匹配","Unsupported game build");
            detail.Text=L("此安装包只适配 Steam 构建 "+Bundle.Build+"。游戏更新后请使用对应版本。","This package targets Steam build "+Bundle.Build+". Please use a compatible release.");
        } else if(state.Status=="conflict"){
            warn=true;title.Text=L("检测到文件冲突","File conflict");
            detail.Text=state.Conflict+Environment.NewLine+L("已有文件被保留。请检查版本、同名 Mod 或已禁用的条目。","Existing files were kept. Check the version, duplicate mods or disabled entries.");
        } else if(state.Status=="installed"){
            title.Text=L("已安装并通过文件校验","Installed and verified");
            detail.Text=L("Ghost Stage Shuffle 和 UE4SS 4.0.0 已就绪。关闭此窗口，正常启动游戏即可。","Ghost Stage Shuffle and UE4SS 4.0.0 are ready. Close setup and start the game normally.");
            go.Text=L("完成","Done");
        } else {
            title.Text=state.Managed?L("可以修复安装","Repair available"):L("可以安装","Ready to install");
            detail.Text=state.Reuse?
                L("已检测到 UE4SS 4.0.0。仅安装换场插件，保留当前加载器、配置和其他 Mod。","UE4SS 4.0.0 found. Setup will add only the mod and keep your loader, settings and other mods.") :
                L("内含 UE4SS 4.0.0 和换场插件，无需联网下载。不会修改游戏主程序或存档。","Includes UE4SS 4.0.0 and the mod. No downloads needed. The game executable and saves stay untouched.");
            go.Text=state.Managed?L("修复","Repair"):L("安装","Install");
        }
        exit.Visible=busy || state==null || state.Running || state.Status!="installed";
        notice.BackColor=warn?C("#FFF1DD"):C("#E2F3EF");
        title.ForeColor=bar.BackColor=warn?C("#8A4A10"):green;
    }
}
internal static class Program {
    [STAThread] static void Main(){
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        using(var mutex=new System.Threading.Mutex(false,@"Local\GhostStageShuffle.Setup.1001")) {
            bool entered=false;
            try {entered=mutex.WaitOne(0);} catch(System.Threading.AbandonedMutexException){entered=true;}
            if(entered) {try{Application.Run(new Window());}finally{mutex.ReleaseMutex();}}
            else MessageBox.Show("Ghost Stage Shuffle Setup is already open.\n安装程序已打开。");
        }
    }
}
}
