# Đóng gói phần INET 4.7.0 cần khi CHẠY (libINET.dll đã build, NED, ảnh) thành một zip
# để đăng lên GitHub Release; setup.cmd tải zip này về deps/ nên người dùng không phải build INET.
# Dùng: python tools/pack_inet.py  -> dist/inet-4.7.0-win64-omnetpp6.5.zip
import pathlib, zipfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
INET = ROOT / "deps" / "inet-4.7.0"
OUT = ROOT / "dist" / "inet-4.7.0-win64-omnetpp6.5.zip"
SKIP = {".cc", ".h", ".o", ".d", ".msg", ".a", ".obj", ".pdb"}  # mã nguồn/đối tượng build: không cần khi chạy

def wanted(p: pathlib.Path) -> bool:
    rel = p.relative_to(INET).parts
    if rel[0] in ("images",) or p.name in ("Version", "LICENSE.md", ".nedfolders", ".oppfeaturestate"):
        return True
    return rel[0] == "src" and p.suffix not in SKIP and not p.name.endswith(("_m.cc", "_m.h"))

OUT.parent.mkdir(exist_ok=True)
files = [p for p in INET.rglob("*") if p.is_file() and wanted(p)]
assert (INET / "src" / "libINET.dll") in files, "chưa build INET (thiếu src/libINET.dll)"
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in files:
        z.write(p, pathlib.Path("inet-4.7.0") / p.relative_to(INET))
print(f"{len(files)} files -> {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")
