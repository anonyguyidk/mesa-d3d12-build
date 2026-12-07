"""
Post-process the upstream UWP port for this repository's extra requirements.

The upstream port (veroxsity/mesa-uwp b15fd09) adds the UWP GDI shim
functions to src/gallium/targets/wgl/gallium_wgl.def.in so that opengl32.dll
and libgallium_wgl.dll export them. Verify that happened and, if the export
list is missing entries, add them.
"""

import os
import sys


def mesa_root():
    """Locate the Mesa source tree.

    The script may be run from the repository root (Mesa tree in ./mesa) or
    from inside the Mesa tree itself (the CI layout).
    """
    here = os.path.abspath(os.getcwd())
    for cand in (os.path.join(here, "mesa"), here,
                 os.path.join(os.path.dirname(here), "mesa")):
        if os.path.isfile(os.path.join(cand, "meson.build")) and \
           os.path.isdir(os.path.join(cand, "src")):
            return cand
    fail("could not locate the Mesa source tree "
         "(expected ./mesa/meson.build or ./meson.build next to src/)")

DEF_FILE = os.path.join(mesa_root(), "src/gallium/targets/wgl/gallium_wgl.def.in")

UWP_EXPORTS = [
    "GetDC",
    "ReleaseDC",
    "GetClientRect",
    "DestroyWindow",
    "GetPixelFormat",
    "DescribePixelFormat",
    "SetPixelFormat",
    "WindowFromDC",
    "CreateWindowEx",
    "AdjustWindowRectEx",
]


def fail(msg):
    print(f"ERROR: {msg}")
    sys.exit(1)


if not os.path.exists(DEF_FILE):
    fail(f"{DEF_FILE} not found")

with open(DEF_FILE, "r", encoding="utf-8") as f:
    content = f.read()

missing = [name for name in UWP_EXPORTS if name not in content]
if not missing:
    print("All UWP GDI shim exports are already present in " + DEF_FILE)
    sys.exit(0)

print(f"Adding missing UWP GDI shim exports: {missing}")
content = content.rstrip() + "\n\n; UWP GDI stub functions - exported so EGL can use them\n"
content += "".join(f"{name}\n" for name in missing)

with open(DEF_FILE, "w", encoding="utf-8") as f:
    f.write(content)
print("Patched " + DEF_FILE)
