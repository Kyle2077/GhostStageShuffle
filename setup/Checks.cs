using System;
using System.IO;
using System.Drawing;
using System.Windows.Forms;
using System.Reflection;
using System.Linq;
using System.Diagnostics;
using System.Threading;
using Shuffle;

class Checks {
    static string root, bin;
    static int passed;
    static string At(string p){return Path.Combine(bin,p);}
    static void Require(bool ok,string msg){
        if(!ok)throw new InvalidOperationException(msg);
        Console.WriteLine("PASS "+msg);passed++;
    }
    static T Get<T>(Window win,string name){
        return (T)typeof(Window).GetField(name,BindingFlags.NonPublic|BindingFlags.Instance).GetValue(win);
    }
    static void Idle(Window win) {
        var sw=Stopwatch.StartNew();
        do {
            Application.DoEvents();Thread.Sleep(10);
            if(sw.ElapsedMilliseconds>15000) throw new TimeoutException("Timed out waiting for window");
        } while(Get<bool>(win,"busy"));
        Application.DoEvents();
    }
    static void Render(string kind, bool chinese){
        var win=new Window();
        try {
            win.ShowInTaskbar=false;
            win.Opacity=0;
            win.StartPosition=FormStartPosition.Manual;
            win.Location=new Point(-16000,-16000);
            win.Show();
            Idle(win);
            typeof(Window).GetField("cn",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(win,chinese);
            var path=Get<TextBox>(win,"path");
            path.Text=root;
            Get<System.Windows.Forms.Timer>(win,"debounce").Stop();
            typeof(Window).GetField("edit",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(win,false);
            typeof(Window).GetField("state",BindingFlags.NonPublic|BindingFlags.Instance).SetValue(win,Engine.Inspect(root));
            typeof(Window).GetMethod("UpdateView",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(win,null);
            using(var bmp=new Bitmap(win.Width,win.Height)) {
                win.DrawToBitmap(bmp,new Rectangle(0,0,bmp.Width,bmp.Height));
                bmp.Save(kind+".png");
            }
            if(kind=="clean") {
                typeof(Window).GetMethod("SetPath",BindingFlags.NonPublic|BindingFlags.Instance).Invoke(win,new object[]{root});
                Idle(win);
                Require(path.Text==root&&Get<State>(win,"state").Root==root && Get<State>(win,"state").CanInstall,"GUI confirms sandbox path");
                var b=Get<Button>(win,"go");
                Require(b.CanSelect && b.Enabled,"install button enabled after detection");
                b.PerformClick();
                Idle(win);
                Require(Get<State>(win,"state").Status=="installed" && Get<Button>(win,"remove").Visible,"GUI install click and completion");
                Engine.Remove(root,true);
            }
            win.Close();
        } catch(Exception e) { Console.Error.WriteLine(e.ToString());throw; }
    }
    static void Reject(string msg) {
        bool blocked=false;
        try{Engine.Install(root);}catch(IOException){blocked=true;}
        Require(blocked,msg);
    }
    [STAThread] static void Main(string[] args){
        try {Application.EnableVisualStyles();Test(args);}
        catch(Exception e){Console.Error.WriteLine(e);Environment.ExitCode=1;}
    }
    static void Test(string[] args){
        root=Path.GetFullPath(args[0]);bin=Path.Combine(root,Engine.Binary);
        if(!root.StartsWith(Path.GetFullPath(Path.GetTempPath()),StringComparison.OrdinalIgnoreCase) ||
           !File.Exists(Path.Combine(root,"GSS-fixture.marker"))) throw new InvalidOperationException("Expected temporary copy");
        Require(Steam.Detect().Equals(args[1],StringComparison.OrdinalIgnoreCase),"real Steam library auto-detection (read only)");
        var actual=Engine.Inspect(args[1]);
        Require(actual.Supported && (actual.Status=="installed" || actual.CanInstall),"inspect Steam folder without writing");
        Require(Engine.Inspect("").Status=="invalid","empty folder");
        Require(Engine.Inspect(Path.GetTempPath()).Status=="invalid","wrong folder");
        Require(Engine.Inspect(root).Status=="install","fresh target");
        Require(Engine.Inspect(bin).Root==root,"Win64 folder normalization");
        Render("clean",true);
        File.WriteAllText(At("dwmapi.dll"),"other program");
        Reject("different proxy refused");
        Require(File.ReadAllText(At("dwmapi.dll"))=="other program","foreign proxy preserved");
        File.Delete(At("dwmapi.dll"));
        var s=Engine.Install(root);
        Require(s.Status=="installed"&&s.OwnLoader&&s.RemoveLoader,"standalone install and hash verification");
        Render("installed",false);
        string mod=At(Engine.Mod+"Scripts/main.lua");
        byte[] original=File.ReadAllBytes(mod);
        File.Delete(mod);
        Require(Engine.Inspect(root).Status=="install","missing script detected");
        Engine.Install(root);
        Require(original.SequenceEqual(File.ReadAllBytes(mod)),"missing script repaired");
        File.AppendAllText(mod,"-- user edit");
        Reject("modified plugin not overwritten");
        File.WriteAllBytes(mod,original);
        string game=At(Engine.Exe);
        using(var stream=File.Open(game,FileMode.Append))stream.WriteByte(1);
        Require(Engine.Inspect(root).Status=="version","game update detected");
        Require(Engine.Remove(root,true).Status=="version","uninstall after build change");
        using(var stream=File.Open(game,FileMode.Open,FileAccess.Write))stream.SetLength(stream.Length-1);
        Require(!File.Exists(At(Engine.Proxy))&&!Directory.Exists(At("ue4ss")),"clean removal");
        Directory.CreateDirectory(At("ue4ss"));
        string oldlog=At("ue4ss/UE4SS.log");
        File.WriteAllText(oldlog,"previous run");
        Require(Engine.Install(root).Status=="installed","reinstall with logs from previous version");
        var removed=Engine.Remove(root,true);
        Require(removed.CanInstall&&File.ReadAllText(oldlog)=="previous run","log kept during removal and reinstall possible");
        Engine.Install(root);
        string other=At("ue4ss/Mods/SomeoneElse");
        Directory.CreateDirectory(other);
        File.WriteAllText(Path.Combine(other,"enabled.txt"),"keep");
        string settings=At("ue4ss/UE4SS-settings.ini");
        File.AppendAllText(settings,"\r\n;custom setting\r\n");
        string settingsHash=Engine.Hash(settings);
        var after=Engine.Remove(root,true);
        Require(File.Exists(At(Engine.Proxy))&&after.Reuse&&File.ReadAllText(Path.Combine(other,"enabled.txt"))=="keep","keep newly shared loader and another mod");
        string config=At("ue4ss/Mods/mods.txt");
        File.WriteAllText(config,"SomeoneElse : 1\r\nGhostStageShuffle : 0\r\n");
        Reject("disabled mod remains disabled");
        File.WriteAllText(config,"SomeoneElse : 1\r\n");
        string configHash=Engine.Hash(config);
        Require(Engine.Install(root).Reuse,"reuse already installed UE4SS");
        Require(Engine.Hash(settings)==settingsHash&&Engine.Hash(config)==configHash,"keep existing user settings and mod list");
        Engine.Remove(root,true);
        Require(File.Exists(At(Engine.Runtime))&&Engine.Hash(settings)==settingsHash&&Engine.Hash(config)==configHash,
            "uninstall retains existing runtime");
        File.WriteAllText(At("UE4SS/override.txt"),"custom game");
        Require(Engine.Inspect(root).Status=="conflict","custom loader location");
        File.Delete(At("UE4SS/override.txt"));
        string collision=At(Engine.Mod+"Scripts");
        Directory.CreateDirectory(Path.GetDirectoryName(collision));
        File.WriteAllText(collision,"not a directory");
        Reject("unknown addon remnants preserved");
        File.Delete(collision);
        Directory.Delete(At(Engine.Mod));
        File.WriteAllText(At("ue4ss/UE4SS.dll"),"different");
        Reject("mismatched runtime blocked");
        Console.WriteLine(passed+" checks passed");
    }
}
