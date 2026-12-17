"""Offline compatibility tests. No game process, installation or downloads."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pefile
import check_game as check
import runtime as d
from release_mod import native_header


class Profiles(unittest.TestCase):
    def test_unique_or_stop(self):
        image = object.__new__(check.GameImage)
        image.base, image.text = 0x1000, bytes.fromhex("11 22 33 11 44 33")
        self.assertEqual(image.unique("test","11 ?? 33",0x1003,0x1006),0x1003)
        for pattern in ("11 ?? 33","11 66 33"):
            with self.assertRaises(check.Incompatible):
                image.unique("test",pattern)

    def test_incomplete_profile(self):
        with self.assertRaises(SystemExit):
            native_header(dict(d.PROFILE,locations={}))
        with self.assertRaises(SystemExit):
            native_header(dict(d.PROFILE,stages={"100":"Non-battle"}))

    def test_candidate_is_never_active(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            expected=dict(d.PROFILE,build="123")
            with patch.object(d,"ROOT",root), patch.object(check,"inspect",return_value=expected), \
                 patch("sys.argv",["check_game.py","--candidate"]), patch("sys.stdout",io.StringIO()):
                check.main()
                candidate=root/"build/game_build.candidate.json"
                self.assertEqual(json.loads(candidate.read_text()),expected)
                self.assertFalse((root/"game_build.json").exists())
                with patch.object(check,"inspect",side_effect=check.Incompatible("drift")):
                    with self.assertRaises(check.Incompatible):
                        check.main()
                self.assertFalse(candidate.exists())


@unittest.skipUnless((d.BIN/d.EXE).is_file(),"Requires a local Steam copy")
class InstalledGame(unittest.TestCase):
    def test_profile_matches_local_copy(self):
        self.assertEqual(check.inspect(),d.PROFILE)

    def test_reject_changed_field(self):
        # Substitute a single read in memory, leaving the game file unmodified.
        with pefile.PE(str(d.BIN/d.EXE),fast_load=True) as pe:
            image=check.GameImage(pe)
            original=pe.get_data
            field=int(d.PROFILE["locations"]["NEXT_BATTLE"],16)+0x1e2
            def altered(rva,*args,**kwargs):
                if rva==field:
                    return bytes(3)
                return original(rva,*args,**kwargs)
            with patch.object(pe,"get_data",side_effect=altered):
                with self.assertRaisesRegex(check.Incompatible,"Pending stage read"):
                    image.inspect()

    def test_reject_changed_stage_catalog(self):
        with pefile.PE(str(d.BIN/d.EXE),fast_load=True) as pe:
            with patch.dict(d.PROFILE,stages={}):
                with self.assertRaisesRegex(check.Incompatible,"Stage list changed"):
                    check.GameImage(pe).arenas()


if __name__=="__main__":
    unittest.main()
