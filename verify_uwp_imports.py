"""
Verify that the built DLLs import the UWP (AppContainer) C runtime.

Why this check exists
---------------------
The reference UWP runtime DLLs that ship in mesa-runtime/ are built for an
AppContainer.  Their import tables look like this:

    VCRUNTIME140_APP.dll, VCRUNTIME140_1_APP.dll, MSVCP140_APP.dll,
    vccorlib140_app.DLL, api-ms-win-core-*.dll, api-ms-win-crt-*.dll

and they never import the *desktop* C runtime (VCRUNTIME140.dll,
VCRUNTIME140_1.dll, MSVCP140.dll).

The desktop C runtime is NOT available to an AppContainer: only the "_app"
variants are.  A DLL that imports VCRUNTIME140.dll therefore fails to load
inside the UWP host even though it loads fine on the desktop.

Which C runtime gets linked is decided by MSBuild, not by the compiler
driver: with <ApplicationType>Windows Store</ApplicationType> and
<AppContainerApplication>true</AppContainerApplication> in the vcxproj,
MSBuild selects the store ("_app") CRT and adds WindowsApp.lib.  Meson's
Ninja backend has no equivalent, it only passes /APPCONTAINER, so a Ninja
build silently keeps the desktop CRT.

Usage: python verify_uwp_imports.py <dir-or-file> [...]
"""

import os
import struct
import sys


def parse_pe(path):
    """Return (dll_characteristics, {dll_name: [function, ...]})."""
    with open(path, "rb") as f:
        d = f.read()

    if d[:2] != b"MZ":
        raise ValueError(f"{path}: not a PE file")
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    if d[pe:pe + 4] != b"PE\0\0":
        raise ValueError(f"{path}: bad PE signature")

    num_sections = struct.unpack_from("<H", d, pe + 6)[0]
    opt_off = pe + 24
    magic = struct.unpack_from("<H", d, opt_off)[0]
    pe32plus = magic == 0x20B
    dd_off = opt_off + (112 if pe32plus else 96)

    # IMAGE_DIRECTORY_ENTRY_IMPORT
    import_rva = struct.unpack_from("<I", d, dd_off + 8)[0]

    section_off = opt_off + struct.unpack_from("<H", d, pe + 20)[0]
    sections = []
    for i in range(num_sections):
        off = section_off + i * 40
        vsize, vaddr, rsize, raddr = struct.unpack_from("<IIII", d, off + 8)
        sections.append((vaddr, vsize, raddr, rsize))

    def rva_to_offset(rva):
        for vaddr, vsize, raddr, rsize in sections:
            if vaddr <= rva < vaddr + max(vsize, rsize):
                return raddr + (rva - vaddr)
        return None

    # IMAGE_DLLCHARACTERISTICS
    dllchars = struct.unpack_from("<H", d, opt_off + 70)[0]

    imports = {}
    if not import_rva:
        return dllchars, imports

    off = rva_to_offset(import_rva)
    while off is not None:
        entry = d[off:off + 20]
        if len(entry) < 20 or entry == b"\0" * 20:
            break
        oft, _, _, name_rva, first_thunk = struct.unpack_from("<IIIII", entry, 0)
        if name_rva == 0:
            break
        name_off = rva_to_offset(name_rva)
        dll_name = d[name_off:d.index(b"\0", name_off)].decode("latin1")

        funcs = []
        thunk_rva = oft if oft else first_thunk
        thunk_off = rva_to_offset(thunk_rva)
        if thunk_off is not None:
            step = 8 if pe32plus else 4
            while True:
                if pe32plus:
                    value = struct.unpack_from("<Q", d, thunk_off)[0]
                    ordinal_flag = 1 << 63
                else:
                    value = struct.unpack_from("<I", d, thunk_off)[0]
                    ordinal_flag = 1 << 31
                if value == 0:
                    break
                if value & ordinal_flag:
                    funcs.append(f"#{value & 0xFFFF}")
                else:
                    hint_off = rva_to_offset(value & 0x7FFFFFFF)
                    end = d.index(b"\0", hint_off + 2)
                    funcs.append(d[hint_off + 2:end].decode("latin1"))
                thunk_off += step
        imports[dll_name] = funcs
        off += 20

    return dllchars, imports


# The desktop C runtime must not be referenced from an AppContainer binary.
DESKTOP_CRT = {
    "VCRUNTIME140.dll",
    "VCRUNTIME140_1.dll",
    "MSVCP140.dll",
    "VCRUNTIME140D.dll",
    "VCRUNTIME140_1D.dll",
    "MSVCP140D.dll",
}

# The store C runtime, as used by the reference UWP runtime DLLs.
STORE_CRT = {
    "VCRUNTIME140_APP.dll",
    "VCRUNTIME140_1_APP.dll",
    "MSVCP140_APP.dll",
    "vccorlib140_app.DLL",
}

IMAGE_DLLCHARACTERISTICS_APPCONTAINER = 0x1000


def collect(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            for name in sorted(os.listdir(p)):
                if name.lower().endswith(".dll"):
                    files.append(os.path.join(p, name))
        elif p.lower().endswith(".dll"):
            files.append(p)
    return files


def main(argv):
    if len(argv) < 2:
        print("usage: verify_uwp_imports.py <dir-or-dll> [...]")
        return 2

    files = collect(argv[1:])
    if not files:
        print("ERROR: no DLLs found to verify")
        return 1

    failures = []
    warnings = []

    for path in files:
        dllchars, imports = parse_pe(path)
        names = set(imports)
        base = os.path.basename(path)

        desktop = sorted(names & DESKTOP_CRT)
        store = sorted(names & STORE_CRT)
        appcontainer = bool(dllchars & IMAGE_DLLCHARACTERISTICS_APPCONTAINER)

        print(f"--- {base} ---")
        print(f"  dll characteristics : 0x{dllchars:04X}"
              f"  APPCONTAINER={'yes' if appcontainer else 'NO'}")
        print(f"  store CRT imports   : {', '.join(store) if store else '(none)'}")
        print(f"  desktop CRT imports : {', '.join(desktop) if desktop else '(none)'}")
        print("  all imports         :")
        for dll in sorted(names):
            print(f"      {dll}")

        if not appcontainer:
            failures.append(f"{base}: IMAGE_DLLCHARACTERISTICS_APPCONTAINER is not set")
        if desktop:
            failures.append(
                f"{base}: imports the desktop C runtime ({', '.join(desktop)}); "
                "an AppContainer can only load the _app variants")
        if not store:
            warnings.append(f"{base}: imports no store C runtime (_app) library")
        if "KERNEL32.dll" in names:
            warnings.append(
                f"{base}: imports KERNEL32.dll directly "
                "(the reference UWP DLLs do not)")

    print()
    for w in warnings:
        print(f"WARN: {w}")
    for f in failures:
        print(f"FAIL: {f}")

    if failures:
        print()
        print(f"UWP import verification FAILED ({len(failures)} problem(s))")
        return 1

    print()
    print("UWP import verification PASSED: store C runtime, no desktop C runtime")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
