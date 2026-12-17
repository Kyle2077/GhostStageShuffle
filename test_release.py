"""Portable add-on checks use an isolated directory, a Lua host and synthetic slots."""
import ctypes, json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from release_mod import VERSION, compile_mod, d, unpack


def child(folder,fixture):
    from lupa.lua54 import LuaRuntime
    lua=LuaRuntime()
    if fixture:
        mod=ctypes.CDLL(str(folder/"GhostStageShuffle.dll"))
        assert mod.FixtureInit(11,1)==1
    start=lua.eval('function(file) assert(loadfile(file))() end')
    # Windows Lua 5.4 loadfile and loadlib use the narrow CRT path encoding.
    file=(folder/"main.lua").as_posix().encode("mbcs",errors="strict")
    start(file)
    start(file)
    if not fixture:
        return
    for stage in [11,29,13,0,23]:
        mod.AddDraw(stage)
    mod.Target(7)
    assert mod.PrepareFixture(0)==19  # cancellation followed by normal rematch
    assert mod.Current()==11 and mod.GetCount(2)==0
    mod.Commit(7,1,0)                 # wrong game route
    mod.PrepareFixture(1)
    assert mod.Current()==11 and mod.GetCount(2)==0
    # The original game store still wrote 7 even though the mod ignored that route.
    mod.Target(7)
    mod.Commit(7,1,1)                 # explicit re-selection of the same ghost
    mod.PrepareFixture(1)
    assert mod.Current()==11 and mod.GetCount(2)==0
    mod.Target(6)
    mod.Commit(6,1,1)
    mod.PrepareFixture(2)             # unrelated setup must consume stale confirmation
    mod.PrepareFixture(1)
    assert mod.Current()==11 and mod.GetCount(2)==0
    mod.Target(7)
    mod.Commit(7,0,1)                 # wrong opponent slot
    mod.PrepareFixture(1)
    assert mod.Current()==11 and mod.GetCount(2)==0
    for i in range(8,20):
        mod.Target(i)
        old=mod.Current()
        assert mod.Commit(i,1,1)==927 and mod.PrepareFixture(1)==19
        assert mod.Current()!=old
    mod.PrepareFixture(0)
    assert mod.GetCount(1)==19


class Portable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        root=Path(cls.temp.name)
        cls.root=root
        cls.files=unpack()
        for name,data in cls.files.items():
            p=root/"install A"/name
            p.parent.mkdir(exist_ok=True,parents=True)
            p.write_bytes(data)
        cls.folder=root/"install A"/d.ADDON/"Scripts"
        cls.fixture=compile_mod(root,True)

    def launch(self,folder,user,fixture):
        env=dict(os.environ,LOCALAPPDATA=str(user),PYTHONIOENCODING="utf-8")
        out=subprocess.run([sys.executable,__file__,"child",folder,str(int(fixture))],
                           env=env,cwd=self.root,capture_output=True,encoding="utf8",errors="replace",timeout=20)
        self.assertEqual(out.returncode,0,out.stdout+out.stderr)
        self.assertNotIn("failed",out.stdout)

    def test_public_dll_wrong_host(self):
        path=self.root/"hosttest"
        path.mkdir()
        self.launch(self.folder,path,False)
        log,=(path/"GhostStageShuffle/Logs").glob("*.jsonl")
        self.assertEqual([json.loads(line)["event"] for line in log.read_text().splitlines()],
                         ["starting","unsupported_build"])

    def test_persistence_logs_and_local_scope(self):
        other=self.root/"localized 游戏"/"Scripts"
        other.mkdir(parents=True)
        shutil.copyfile(self.folder/"main.lua",other/"main.lua")
        shutil.copyfile(self.fixture,other/"GhostStageShuffle.dll")
        user=self.root/"local 日志"
        user.mkdir()
        for _ in range(2):
            self.launch(other,user,True)
        logs=list((user/"GhostStageShuffle/Logs").glob("*.jsonl"))
        self.assertEqual(len(logs),2)
        for log in logs:
            data=[json.loads(line) for line in log.read_text().splitlines()]
            self.assertTrue(all(set(entry)=={"utc","version","target_build","event","current","pending"}
                                and entry["version"]==VERSION and entry["target_build"]==d.BUILD for entry in data))
            events=[row["event"] for row in data]
            self.assertEqual(events[:2],["starting","ready"])
            self.assertEqual(events.count("ready"),1)
            self.assertEqual(events.count("same_ghost"),1)
            self.assertEqual(events.count("context_unverified"),1)
            self.assertEqual(events.count("stage_requested"),12)
            self.assertEqual(events.count("rematch_unchanged"),2)
            self.assertEqual(events.count("configuration_applied"),12)
            for row in data:
                if row["event"]=="stage_requested":
                    self.assertNotEqual(row["current"],row["pending"])

    def test_only_plugin_and_docs(self):
        self.assertEqual(set(self.files),d.ADDON_FILES)
        self.assertFalse(any(x in self.files[d.ADDON+"/Scripts/main.lua"] for x in
                             [b"RegisterKeyBind",b"LoopAsync",b"steam",b"@@RUN@@",b"session.once"]))

if __name__=="__main__":
    if sys.argv[1:2]==["child"]:
        child(Path(sys.argv[2]),sys.argv[3]=="1")
    else:
        unittest.main()
