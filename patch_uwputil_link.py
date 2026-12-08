"""
Fix the duplicate uwp_util symbols in the UWP build.

The upstream UWP port declares idep_uwputil with BOTH link_whole and
link_with for the same static library:

    idep_uwputil = declare_dependency(
      link_whole : _libuwputil,
      link_with : _libuwputil,
    )

link_whole makes every consumer of the dependency bundle a copy of
uwp_util.cpp.obj into its own static library.  vulkan_wsi_deps carries
idep_uwputil into four separate static libraries (libvulkan_lite_runtime,
libvulkan_runtime, libvulkan_instance and libvulkan_wsi); vulkan_dzn.dll
then whole-archives all four, so uwp_util.cpp.obj ends up in the link five
times and the build fails with:

    libvulkan_lite_runtime.a(uwp_util.cpp.obj) : error LNK2005:
      uwp_get_height already defined in libuwputil.a(uwp_util.cpp.obj)
    src\\microsoft\\vulkan\\vulkan_dzn.dll : fatal error LNK1169:
      one or more multiply defined symbols found

Dropping link_whole restores normal archive semantics: libuwputil.a is
linked once and the linker extracts uwp_util.cpp.obj only where the
uwp_get_* symbols are actually referenced - gdi_uwp.cpp for the WGL
frontend and wsi_common_win32.cpp for the Vulkan WSI.  Each shared
library then ends up with exactly one definition of the three symbols,
which is what the reference runtime DLLs contain.
"""

import os
import re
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


def fail(msg):
    print(f"ERROR: {msg}")
    sys.exit(1)


MESON = os.path.join(mesa_root(), "src/util/meson.build")

if not os.path.exists(MESON):
    fail(f"{MESON} not found")

with open(MESON, "r", encoding="utf-8") as f:
    content = f.read()

# Match the idep_uwputil declare_dependency() block.
block_re = re.compile(
    r"(idep_uwputil\s*=\s*declare_dependency\s*\((?P<body>.*?)\))",
    re.DOTALL,
)
match = block_re.search(content)
if not match:
    fail("idep_uwputil declare_dependency() block not found in " + MESON)

body = match.group("body")
new_body, n = re.subn(r"[ \t]*link_whole\s*:\s*_libuwputil\s*,?\s*\n", "", body)
if n == 0:
    if "link_whole" in body:
        fail("unexpected link_whole entry in idep_uwputil: " + body.strip())
    print("idep_uwputil already uses link_with only; no change needed")
    sys.exit(0)

content = content[:match.start()] + "idep_uwputil = declare_dependency(" + new_body + ")" \
    + content[match.end():]

with open(MESON, "w", encoding="utf-8") as f:
    f.write(content)

print("Removed link_whole from idep_uwputil in " + MESON)
print("uwp_util.cpp.obj is now linked exactly once per shared library")
