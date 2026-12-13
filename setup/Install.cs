using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.Win32;

namespace Shuffle {
public static class Steam {
    static string Read(string key, string name) {
        try { return Registry.GetValue(key,name,null) as string; } catch { return null; }
    }
    public static IEnumerable<string> Libraries(string vdf) {
        foreach(Match m in Regex.Matches(vdf,@"(?im)^\s*""(?:path|[0-9]+)""\s+""([^""]+)""")) {
            string path=m.Groups[1].Value.Replace(@"\\",@"\");
            if(Regex.IsMatch(path,@"^[a-zA-Z]:[\\/]")) yield return path;
        }
    }
    public static string Detect() {
        var roots=new[]{Read(@"HKEY_CURRENT_USER\Software\Valve\Steam","SteamPath"),
            Read(@"HKEY_LOCAL_MACHINE\Software\WOW6432Node\Valve\Steam","InstallPath"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),"Steam")};
        var paths=new List<string>();
        foreach(string root in roots.Where(p=>!String.IsNullOrWhiteSpace(p))) {
            paths.Add(root);
            try { paths.AddRange(Libraries(File.ReadAllText(Path.Combine(root,"steamapps","libraryfolders.vdf")))); }
            catch(IOException) {} catch(UnauthorizedAccessException) {} catch(ArgumentException) {}
        }
        string fallback=null;
        foreach(string path in paths.Distinct(StringComparer.OrdinalIgnoreCase)) {
            try {
                string apps=Path.Combine(path,"steamapps");
                string manifest=Path.Combine(apps,"appmanifest_1778820.acf");
                string name="TEKKEN 8";
                if(File.Exists(manifest)) {
                    var m=Regex.Match(File.ReadAllText(manifest),@"(?i)""installdir""\s+""([^""/\\:]+)""");
                    if(m.Success && m.Groups[1].Value!=".." && m.Groups[1].Value!=".") name=m.Groups[1].Value;
                }
                string game=Path.GetFullPath(Path.Combine(apps,"common",name));
                if(File.Exists(Path.Combine(game,Engine.Binary,Engine.Exe))) {
                    if(File.Exists(manifest)) return game;
                    fallback=game;
                }
            } catch(IOException) {} catch(UnauthorizedAccessException) {} catch(ArgumentException) {}
        }
        return fallback??"";
    }
}

public class State {
    public string Root="", Bin="", Status="invalid", Conflict="";
    public bool Supported, Managed, OwnLoader, Reuse, CanRemove, RemoveLoader, Running;
    public List<string> Missing=new List<string>();
    public List<string> RemoveFiles=new List<string>();
    public bool CanInstall { get { return !Running && Supported && Status=="install"; } }
}
public static class Engine {
    public const string Binary=@"Polaris\Binaries\Win64", Exe="Polaris-Win64-Shipping.exe";
    public const string Mod="ue4ss/Mods/GhostStageShuffle/", Proxy="dwmapi.dll", Runtime="ue4ss/UE4SS.dll";
    const string Receipt="ue4ss/GhostStageShuffle.install", Full="GSS-Setup-1 full", Shared="GSS-Setup-1 addon";
    static readonly Encoding UTF8=new UTF8Encoding(false);
    static readonly Dictionary<string,string> hashes=Bundle.Hashes;
    static bool IsMod(string name) { return name.StartsWith(Mod,StringComparison.Ordinal); }
    static int Order(string n) { return n==Proxy?3:n==Receipt?2:IsMod(n)?1:0; }
    public static string Sha(Stream s) {
        using(var sha=SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(s)).Replace("-","").ToLowerInvariant();
    }
    public static string Hash(string p) { using(var file=File.OpenRead(p)) return Sha(file); }
    static string HashBytes(byte[] v) { using(var s=new MemoryStream(v,false)) return Sha(s); }
    static string At(string dir,string name) { return Path.Combine(dir,name.Replace('/','\\')); }
    static bool Present(string p) {return File.Exists(p)||Directory.Exists(p);}
    static bool Link(string p) {
        try {return (File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0;}
        catch(FileNotFoundException) {return false;} catch(DirectoryNotFoundException) {return false;}
    }
    static void CheckPaths(string root) {
        foreach(string part in new[]{@"Polaris",@"Polaris\Binaries",Binary}) {
            if(Link(Path.Combine(root,part))) throw new IOException("Linked game directory: "+part);
        }
        var bin=Path.Combine(root,Binary);
        foreach(string rel in hashes.Keys.Concat(new[]{Receipt,Exe,"ue4ss/Mods/mods.json"})) {
            string path=bin;
            foreach(string part in rel.Split('/')) {
                path=Path.Combine(path,part);
                if(Link(path)) throw new IOException("Linked path: "+rel);
            }
        }
    }
    public static bool Busy() {
        bool running=false;
        foreach(string name in new[]{"TEKKEN 8","Polaris-Win64-Shipping"})
            foreach(var p in Process.GetProcessesByName(name)) {using(p){running=true;}}
        return running;
    }
    static bool Match(string bin,string name) {
        var path=At(bin,name);
        return File.Exists(path) && Hash(path)==hashes[name];
    }
    static bool ExistingLoaderFiles(string bin) {
        var folder=At(bin,"ue4ss");
        if(!Directory.Exists(folder)) return File.Exists(folder);
        foreach(string item in Directory.EnumerateFileSystemEntries(folder)) {
            if(File.Exists(item) && string.Equals(Path.GetFileName(item),"UE4SS.log",StringComparison.OrdinalIgnoreCase)) continue;
            if(Directory.Exists(item) && string.Equals(Path.GetFileName(item),"Mods",StringComparison.OrdinalIgnoreCase)
                && !Directory.EnumerateFileSystemEntries(item).Any()) continue;
            return true;
        }
        return false;
    }
    static bool ChangedOrInUse(State s) {
        string mods=At(s.Bin,"ue4ss/Mods");
        foreach(string name in hashes.Keys.Where(n=>!IsMod(n)))
            if(Present(At(s.Bin,name))&&!Match(s.Bin,name)) return true;
        if(Directory.Exists(mods)) {
            foreach(string item in Directory.EnumerateFileSystemEntries(mods)) {
                string file=Path.GetFileName(item);
                if(!String.Equals(file,"GhostStageShuffle",StringComparison.OrdinalIgnoreCase) &&
                   !String.Equals(file,"mods.txt",StringComparison.OrdinalIgnoreCase)) return true;
            }
        }
        foreach(string extra in new[]{"override.txt","ue4ss/override.txt","ue4ss/UE4SS_SDK_Backends","ue4ss/CustomGameConfigs","ue4ss/UE4SS_Signatures"})
            if(Present(At(s.Bin,extra))) return true;
        return hashes.Keys.Any(n=>IsMod(n)&&Present(At(s.Bin,n))&&!Match(s.Bin,n));
    }
    public static State Inspect(string input) {
        var s=new State();
        if(String.IsNullOrWhiteSpace(input)) return s;
        string root=Path.GetFullPath(input.Trim().Trim('"')).TrimEnd('\\','/');
        if(String.Equals(Path.GetFileName(root),"Win64",StringComparison.OrdinalIgnoreCase) &&
           root.EndsWith(@"\"+Binary,StringComparison.OrdinalIgnoreCase))
            root=root.Substring(0,root.Length-Binary.Length-1);
        s.Root=root;
        s.Bin=Path.Combine(root,Binary);
        if(!File.Exists(Path.Combine(s.Bin,Exe))) return s;
        CheckPaths(root);
        s.Running=Busy();
        string receipt=At(s.Bin,Receipt);
        string value=File.Exists(receipt) && new FileInfo(receipt).Length<100?File.ReadAllText(receipt):"";
        s.Managed=value==Full||value==Shared;
        s.OwnLoader=value==Full;
        string mod=At(s.Bin,Mod);
        bool hasAddon=Match(s.Bin,Mod+"Scripts/GhostStageShuffle.dll") &&
                      Match(s.Bin,Mod+"Scripts/main.lua");
        if(s.Managed||hasAddon) {
            foreach(string n in hashes.Keys.Where(IsMod)) if(Match(s.Bin,n)) s.RemoveFiles.Add(n);
            s.CanRemove=true;
            s.RemoveLoader=s.OwnLoader&&!ChangedOrInUse(s);
            if(s.RemoveLoader)
                foreach(string n in hashes.Keys.Where(n=>!IsMod(n))) if(Match(s.Bin,n)) s.RemoveFiles.Add(n);
            if(s.Managed) s.RemoveFiles.Add(Receipt);
        }
        s.Supported=Hash(Path.Combine(s.Bin,Exe))==Bundle.Game;
        if(!s.Supported) {s.Status="version";return s;}
        if(Present(receipt)&&!s.Managed) return Conflict(s,Receipt);
        foreach(string other in new[]{"override.txt","UE4SS.dll","version.dll","winmm.dll","ue4ss/override.txt"})
            if(Present(At(s.Bin,other))) return Conflict(s,other);
        foreach(string n in new[]{Proxy,Runtime})
            if(Present(At(s.Bin,n))&&!Match(s.Bin,n)) return Conflict(s,n);
        s.Reuse=!s.OwnLoader && Match(s.Bin,Proxy)&&Match(s.Bin,Runtime);
        if(!s.OwnLoader && !s.Reuse && (s.Managed || Present(At(s.Bin,Proxy)) ||
            ExistingLoaderFiles(s.Bin) || Present(At(s.Bin,"Mods")))) return Conflict(s,"UE4SS");
        if(s.Reuse && !File.Exists(At(s.Bin,"ue4ss/UE4SS-settings.ini"))) return Conflict(s,"UE4SS-settings.ini");
        string mods=At(s.Bin,"ue4ss/Mods/mods.txt");
        if(File.Exists(mods) && Regex.IsMatch(File.ReadAllText(mods),@"(?im)^\s*GhostStageShuffle\s*:\s*0\b"))
            return Conflict(s,"mods.txt");
        if(!s.Managed && !hasAddon && Directory.Exists(mod) && Directory.EnumerateFileSystemEntries(mod).Any())
            return Conflict(s,"GhostStageShuffle");
        foreach(string n in hashes.Keys.OrderBy(Order)) {
            if(!IsMod(n)&&s.Reuse) continue;
            if(!Present(At(s.Bin,n))) {s.Missing.Add(n);continue;}
            if(!Match(s.Bin,n) && (IsMod(n)||n==Runtime||n==Proxy)) return Conflict(s,n);
        }
        s.Status=s.Missing.Count==0?"installed":"install";
        return s;
    }
    static State Conflict(State s,string path){s.Status="conflict";s.Conflict=path;return s;}

    static Dictionary<string,byte[]> Payload() {
        var result=new Dictionary<string,byte[]>();
        using(var raw=Assembly.GetExecutingAssembly().GetManifestResourceStream("files.zip")) {
            if(raw==null || Sha(raw)!=Bundle.Archive) throw new IOException("Invalid archive.");
            raw.Position=0;
            using(var zip=new ZipArchive(raw,ZipArchiveMode.Read)) {
                if(zip.Entries.Count!=hashes.Count) throw new IOException("Invalid file list.");
                foreach(var item in zip.Entries) {
                    if(!hashes.ContainsKey(item.FullName)||item.Length>32*1024*1024) throw new IOException("Invalid entry.");
                    using(var stream=item.Open()) using(var buffer=new MemoryStream()) {
                        stream.CopyTo(buffer);
                        byte[] bytes=buffer.ToArray();
                        if(HashBytes(bytes)!=hashes[item.FullName]) throw new IOException("Invalid checksum: "+item.FullName);
                        result.Add(item.FullName,bytes);
                    }
                }
            }
        }
        return result;
    }
    static byte[] Marker(bool own){return UTF8.GetBytes(own?Full:Shared);}
    static void Create(string path,byte[] bytes) {
        using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
            try { f.Write(bytes,0,bytes.Length);f.Flush(true); }
            catch {f.Close();File.Delete(path);throw;}
        }
    }
    static void EmptyDirs(string bin) {
        foreach(string name in new[]{Mod+"Scripts",Mod,"ue4ss/Mods","ue4ss"}) {
            var p=At(bin,name);
            if(Directory.Exists(p)&&!Link(p)&&!Directory.EnumerateFileSystemEntries(p).Any()) Directory.Delete(p);
        }
    }
    public static State Install(string path) {
        var s=Inspect(path);
        if(!s.CanInstall) throw new IOException(s.Running?"game running":"Unavailable: "+s.Status+" "+s.Conflict);
        var data=Payload();
        var todo=new List<string>(s.Missing);
        if(!s.Managed) {data.Add(Receipt,Marker(!s.Reuse));todo.Add(Receipt);}
        var made=new List<string>();
        try {
            foreach(string n in todo.OrderBy(Order)) {
                CheckPaths(s.Root);
                if(n==Proxy && Busy()) throw new IOException("game running");
                var dst=At(s.Bin,n);
                Directory.CreateDirectory(Path.GetDirectoryName(dst));
                Create(dst,data[n]);
                made.Add(n);
                if(Hash(dst)!=HashBytes(data[n])) throw new IOException("Verification failed: "+n);
            }
            State after=Inspect(s.Root);
            if(after.Status!="installed") throw new IOException("Verification failed: "+after.Status);
            return after;
        } catch {
            made.Reverse();
            foreach(string n in made) {
                var dst=At(s.Bin,n);
                if(File.Exists(dst)&&!Link(dst)&&Hash(dst)==HashBytes(data[n])) File.Delete(dst);
            }
            EmptyDirs(s.Bin);
            throw;
        }
    }
    public static State Remove(string path, bool allowLoader) {
        var s=Inspect(path);
        if(s.Running||!s.CanRemove) throw new IOException("Cannot uninstall.");
        var deleted=new Dictionary<string,byte[]>();
        try {
            foreach(string n in s.RemoveFiles.OrderByDescending(Order)) {
                if(!allowLoader && !IsMod(n) && n!=Receipt) continue;
                CheckPaths(s.Root);
                var dst=At(s.Bin,n);
                byte[] data=File.ReadAllBytes(dst);
                if(HashBytes(data)!=(n==Receipt?HashBytes(Marker(s.OwnLoader)):hashes[n])) throw new IOException("Changed: "+n);
                File.Delete(dst);
                deleted.Add(dst,data);
            }
        } catch {
            foreach(var pair in deleted.Reverse()) if(!Present(pair.Key)) Create(pair.Key,pair.Value);
            throw;
        }
        EmptyDirs(s.Bin);
        return Inspect(s.Root);
    }
}
}
