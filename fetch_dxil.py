"""
Fetch the DXC-provided dxil.dll that the Mesa UWP runtime needs.

dxil.dll is NOT built by Mesa.  Mesa's src/microsoft/compiler/dxil_validator.cpp
loads it at run time:

    HMODULE mod = LoadLibraryA("DXIL.dll");
    ...
    DxcCreateInstanceProc dxil_create_func =
        (DxcCreateInstanceProc)GetProcAddress(dxil_mod, "DxcCreateInstance");

so it is a pure run-time drop-in next to libgallium_wgl.dll / opengl32.dll.
It ships in the Microsoft DirectX Shader Compiler (DXC) release archives as
bin/x64/dxil.dll and exports DxcCreateInstance / DxcCreateInstance2.

Usage:  python fetch_dxil.py <destination-directory>
"""

import hashlib
import io
import os
import sys
import urllib.request
import zipfile

# DirectXShaderCompiler v1.8.2505.1 (dxc_2025_07_14.zip).  This is the
# release that matches the reference JavaUWP runtime, which was built on
# 2025-07-14 (PE Time/Date stamp) and exports DxcCreateInstance /
# DxcCreateInstance2.
DXC_VERSION = "v1.8.2505.1"
DXC_ARCHIVE = "dxc_2025_07_14.zip"
DXC_URL = ("https://github.com/microsoft/DirectXShaderCompiler/releases/download/"
           + DXC_VERSION + "/" + DXC_ARCHIVE)
DXC_MEMBER = "bin/x64/dxil.dll"
DXC_SHA256 = "0cf5fa4b90f74550166108b3870c883f4a85243976b246b1da3ea90ad5b92015"


def fail(msg):
    print(f"ERROR: {msg}")
    sys.exit(1)


def main():
    if len(sys.argv) != 2:
        fail("usage: fetch_dxil.py <destination-directory>")
    dest_dir = sys.argv[1]
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, "dxil.dll")

    print(f"Downloading {DXC_URL}")
    with urllib.request.urlopen(DXC_URL, timeout=600) as resp:
        archive = resp.read()
    print(f"Downloaded {len(archive)} bytes")

    with zipfile.ZipFile(io.BytesIO(archive)) as zf:
        if DXC_MEMBER not in zf.namelist():
            fail(f"{DXC_MEMBER} not found in {DXC_ARCHIVE}")
        data = zf.read(DXC_MEMBER)

    actual = hashlib.sha256(data).hexdigest()
    if actual != DXC_SHA256:
        fail(f"dxil.dll checksum mismatch: expected {DXC_SHA256}, got {actual}")
    print("dxil.dll checksum verified")

    with open(dest, "wb") as f:
        f.write(data)
    print(f"Wrote {dest} ({len(data)} bytes)")
    print("dxil.dll fetched successfully")


if __name__ == "__main__":
    main()
