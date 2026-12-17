"""Read-only, offline compatibility checks for the Steam TEKKEN 8 executable.

Follow both result menus to their shared stage configuration. Only a reviewed
profile is compiled. The game process is never opened and nothing is patched.
"""
import argparse
import json
from pathlib import Path
import re
import struct

import pefile
import runtime as d

HEADS = {
    "SLOT_COPY": "83 fa 03 73 45 41 0f 10 00",
    "NEXT_BATTLE": "40 53 55 41 54 41 56 41 57 48 83 ec 40",
    "PICKER": "48 89 5c 24 20 55 56 41 55 41 56 41 57",
}


class Incompatible(ValueError):
    pass


def require(ok, context):
    if not ok:
        raise Incompatible(context)


class GameImage:
    def __init__(self, pe):
        self.pe = pe
        require(pe.FILE_HEADER.Machine == 0x8664, "Expected a Win64 executable")
        text = next(s for s in pe.sections if s.Name.rstrip(b"\0") == b".text")
        self.text, self.base = text.get_data(), text.VirtualAddress

    def unique(self, label, pattern, start=None, end=None):
        # Limit matches to instruction sequences specific to this game's menus.
        regex = b"".join(b"." if b=="??" else re.escape(bytes.fromhex(b))
                         for b in pattern.split())
        lo = 0 if start is None else start-self.base
        hi = len(self.text) if end is None else end-self.base
        require(0 <= lo < hi <= len(self.text), label+" search outside .text")
        matches = re.compile(regex, re.DOTALL).finditer(self.text, lo, hi)
        match = next(matches, None)
        require(match is not None and next(matches, None) is None, label+" missing or ambiguous")
        return self.base + match.start()

    def expect(self, at, code, label):
        value = bytes.fromhex(code)
        require(self.pe.get_data(at,len(value))==value, f"{label} changed at {at:#x}")

    def u32(self, at):
        return struct.unpack("<I", self.pe.get_data(at,4))[0]

    def relative(self, at, opcode):
        self.expect(at,opcode,"Instruction")
        end = at + len(bytes.fromhex(opcode)) + 4
        return end + struct.unpack("<i",self.pe.get_data(end-4,4))[0]

    def call(self, at):
        target = self.relative(at,"e8")
        require(self.base <= target < self.base+len(self.text), "Call outside .text")
        return target

    def cases(self,index_at,table_at,count):
        slots = self.pe.get_data(self.u32(index_at),count)
        table = self.u32(table_at)
        require(len(slots)==count and max(slots)<count, "Invalid switch indices")
        return [self.u32(table+4*i) for i in slots]

    def arenas(self):
        table = self.unique("Stage name switch",
            "81 fa ff 00 00 00 0f 84 ?? ?? ?? ?? 83 fa 67 0f 87 ?? ?? ?? ?? 48 63 c2 48 8d 15")
        require(self.relative(table+24,"48 8d 15")==0, "Unexpected stage table base")
        self.expect(table+31,"0f b6 84 02","Stage switch")
        self.expect(table+39,"8b 8c 82","Stage switch")
        names = {}
        for i,entry in enumerate(self.cases(table+35,table+42,104)[:100]):
            name = self.pe.get_string_at_rva(self.relative(entry,"48 8d 05"),max_length=96).decode("ascii")
            if name and "_Demo" not in name:
                names[str(i)] = name
        require(names==d.PROFILE["stages"], "Stage list changed. Review stage IDs and eligibility.")
        return names

    def inspect(self):
        # Action 21 commits a new ghost. Actions 0 and 27 are the no-change route.
        menu = self.unique("Ghost result switch",
            "83 ff 1b 0f 87 ?? ?? ?? ?? 4c 8d 0d ?? ?? ?? ?? 41 0f b6 84 39 ?? ?? ?? ?? "
            "45 8b 84 81 ?? ?? ?? ?? 4d 03 c1 41 ff e0 45 33 c0 49 8b d4 49 8b cd")
        require(self.relative(menu+9,"4c 8d 0d")==0,"Ghost switch base")
        actions = self.cases(menu+21,menu+29,28)
        replay,change = actions[0],actions[21]
        require(replay==menu+39==actions[27] and change==replay+24
                and actions[25]==actions[5]!=change, "Ghost rematch routes")
        target = self.call(change+3)
        require(target==self.call(change+17), "Ghost target getter")
        self.expect(target,"48 8b 41 28","Ghost location")
        self.expect(change+8,"8b 98 e4 01 00 00","Ghost index")
        self.expect(change+25,"8b 90 e0 01 00 00","Ghost type")
        commit = self.unique("Ghost slot commit",
            "4c 8d 45 10 8b d3 e8 ?? ?? ?? ?? bf 01 00 00 00 8b d7 48 8b 0d",
            change,change+0x400)+6
        after = commit+5
        require(self.relative(change+0x33,"0f 84")==after and
                self.relative(change+0x124,"0f 84")==after and
                self.relative(change+0x114,"e9")==commit-6,"Failed selection must skip commit")
        for branch in (0x7a,0x15c):
            self.expect(change+branch+16,"0f be 5b 18","Ghost slot field")
        for offset in (0xf9,0x1df):
            self.expect(change+offset,"48 89 45 5c","Selected ghost record")
        store = self.call(commit)
        self.expect(store+11,"48 69 d0 84 00 00 00 0f 11 44 0a 30","Opponent record stride and base")
        self.expect(store+0x35,"41 0f 10 40 40 0f 11 44 0a 70 41 8b 40 50","Opponent record tail")
        prepare = self.unique("Configure next ghost battle","41 b0 01 49 8b d4 49 8b cd e8",
                              after,after+0x100)+9
        shared = self.call(prepare)
        require(self.call(replay+9)==shared and self.relative(replay+19,"e9")==prepare+5,
                "Rematch and ghost change must converge")
        self.expect(shared+0x1a,"45 0f b6 e0","Battle configuration flag")
        # VS action 25 draws the stage, then hands off to the same battle setup.
        vs = self.unique("VS stage redraw",
            "48 8b 0d ?? ?? ?? ?? 48 85 c9 74 29 48 8d 15 ?? ?? ?? ?? e8 ?? ?? ?? ?? "
            "48 8b 0d ?? ?? ?? ?? ba 01 00 00 00 8b d8")
        vm = self.unique("VS result switch",
            "48 8d 15 ?? ?? ?? ?? 0f b6 84 32 ?? ?? ?? ?? 8b 8c 82 ?? ?? ?? ?? 48 03 ca ff e1",
            vs-0x200,vs)
        require(self.relative(vm,"48 8d 15")==0,"VS switch base")
        v = self.cases(vm+11,vm+18,28)
        require(v[25]==vs and v[0]!=vs and self.relative(v[0]+0x40,"e9")==shared
                and self.relative(vs+0x4b,"e9")==shared,"VS and ghost setup differ")
        self.expect(vs+0x35,"41 b0 01","VS redraw flag")
        self.expect(v[0]+0x2a,"45 33 c0","VS rematch flag")
        picker = self.call(vs+0x13)
        stage_ui = self.unique("Stage select callback",
             "e8 ?? ?? ?? ?? 89 46 38 89 46 50 b3 01 48 8b 06 48 8b ce ff 90 c0")
        require(picker==self.call(stage_ui),"Stage select and VS must use the same picker")
        options = self.relative(vs+12,"48 8d 15")
        self.expect(options,"00 00","Default stage options")
        # Pending selection, game configuration and stage read-back must agree.
        self.expect(shared+0x15e,"45 84 e4","Configuration gate")
        require(self.relative(shared+0x161,"0f 84")==shared+0x27d,"Rematch bypass")
        params = self.relative(shared+0x167,"48 8b 0d")
        require(params==self.relative(after+7,"48 8b 0d")==self.relative(vs+24,"48 8b 0d"),
                "Selection owners differ")
        param_get = self.call(shared+0x173)
        require(param_get==self.call(vs+0x26)==self.call(after+14),"Selection getters differ")
        self.expect(param_get+0x13,"39 51 08","Selection item type")
        self.expect(shared+0x16e,"ba 01 00 00 00","Stage selection item")
        self.expect(self.call(vs+0x30),"89 51 14","Pending stage write")
        self.expect(shared+0x1e2,"8b 57 14","Pending stage read")
        self.expect(self.call(shared+0x1e8)+15,"89 91 98 01 00 00","Battle stage write")
        self.expect(self.call(shared+0x251),"8b 81 98 01 00 00","Battle stage read")
        self.expect(shared+0x256,"3b e8 49 8b cf 0f 95 c2","Compare stage change")
        owner = self.relative(shared+0x18c,"48 8b 0d")
        ghost_owner = self.unique("Ghost settings owner",
            "48 8b 35 ?? ?? ?? ?? 48 85 f6 75 07 32 c0 e9 ?? ?? ?? ?? ba 01 00 00 00 48 8b 0d",
            menu-0x1400,menu)
        require(owner==self.relative(ghost_owner,"48 8b 35") and
                params==self.relative(ghost_owner+24,"48 8b 0d") and
                param_get==self.call(ghost_owner+31),"Ghost controller context")
        battle = self.call(shared+0x193)
        require(battle==self.call(change+0x7a)==self.call(change+0x15c),"Battle record lookup")
        self.expect(battle+27,"48 8b 40 08","Battle record")
        table = self.call(battle+9)
        self.expect(table+4,"48 83 79 58 00","Battle count")
        self.expect(table+14,"44 8b 81 88 00 00 00 4c 8b 59 78 4d 8b 51 50","Battle key, mask and list")
        self.expect(table+36,"4c 03 59 60","Battle buckets")
        self.expect(table+127,"48 8b 40 18","Battle pointer")
        locations = dict(SLOT_COPY=store,GHOST_COMMITTED=after,NEXT_BATTLE=shared,
                         GHOST_PREPARE=prepare+5,GHOST_REPLAY=replay+14,
                         PICKER=picker,STAGES=self.relative(vs,"48 8b 0d"),VS_OPTIONS=options,
                         CATALOG=self.relative(picker+0x3f,"48 8b 0d"),
                         GAME_STATE=self.relative(picker+0x75,"48 8b 3d"),
                         OWNER=owner,SELECTION=params)
        for key,signature in HEADS.items():
            self.expect(locations[key],signature,key+" entry")
        for key in ("STAGES","CATALOG","GAME_STATE","OWNER","SELECTION"):
            section = self.pe.get_section_by_rva(locations[key])
            require(section and section.Name.rstrip(b"\0")==b".data" and locations[key]%8==0,key)
        return {k:hex(v) for k,v in locations.items()},self.arenas()


def inspect():
    path = d.BIN/d.EXE
    manifest = (d.GAME.parents[1]/"appmanifest_1778820.acf").read_text(encoding="utf-8-sig")
    build = re.search(r'"buildid"\s+"(\d+)"',manifest)
    require(build,"Missing Steam Build ID")
    digest = d.filehash(path)
    with pefile.PE(str(path),fast_load=True) as pe:
        locations,stages = GameImage(pe).inspect()
    require(d.filehash(path)==digest,"Game changed during checks")
    return dict(build=build[1],sha256=digest,locations=locations,stages=stages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="store_true",help="Write a review copy under build/, never deploy")
    args = parser.parse_args()
    path = d.ROOT/"build/game_build.candidate.json"
    if args.candidate:
        path.unlink(missing_ok=True)
    result = inspect()
    print("Steam",result["build"],result["sha256"])
    if args.candidate:
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(result,indent=2)+"\n",encoding="ascii",newline="\n")
        print("Review",path)
    else:
        require(result==d.PROFILE,"Different build or locations. Generate and review a candidate.")
        print("PASS ghost selection, rematch, battle setup, VS picker and stage list")


if __name__=="__main__":
    main()
