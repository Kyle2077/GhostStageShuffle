"""Build the standalone ZIP for extraction into the TEKKEN 8 game root."""
from pathlib import PurePosixPath
from zipfile import ZipFile, ZIP_DEFLATED
from build import d, release, payload

DEST = release.DIST / f"GhostStageShuffle-{release.VERSION}-Portable-x64.zip"
PREFIX = "Polaris/Binaries/Win64/"

def build():
    files = {PREFIX + name: data for name, data in payload().items()}
    for name in files:
        p = PurePosixPath(name)
        d.require(p.as_posix() == name and ".." not in p.parts and "\\" not in name
                  and ":" not in name and p.parts[:3] == ("Polaris","Binaries","Win64"),
                  "Unexpected target path: " + name)
    draft = DEST.with_suffix(".zip.tmp")
    with ZipFile(draft, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(name, data)
    with ZipFile(draft) as archive:
        d.require(archive.namelist() == sorted(files) and len(files) == 9, "Invalid ZIP layout")
        d.require(archive.testzip() is None, "ZIP CRC failure")
        for name, data in files.items():
            d.require(archive.read(name) == data, "Corrupt file: " + name)
    draft.replace(DEST)
    digest = d.filehash(DEST)
    DEST.with_suffix(".zip.sha256").write_text(digest + "  " + DEST.name + "\n", encoding="ascii")
    print(DEST.name, DEST.stat().st_size, digest)

if __name__ == "__main__":
    build()
