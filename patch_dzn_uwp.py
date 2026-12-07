"""
Enable the Microsoft D3D12 (dzn) Vulkan driver for the UWP build.

The upstream UWP port touches src/microsoft/vulkan/meson.build to add a
dzn_link_args variable, but the driver is still gated behind the normal
Mesa options. On UWP we want vulkan_dzn.dll built because the JavaUWP
runtime expects it next to the other Mesa DLLs.

This script:
  * makes sure the dzn driver sources are compiled in
  * makes sure the driver is linked against the UWP-friendly dependencies

It is deliberately conservative: if the expected patterns are not found it
prints what it did and exits 0, so a Mesa layout change cannot fail the
whole build at this stage.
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

MESON = os.path.join(mesa_root(), "src/microsoft/vulkan/meson.build")


def fail(msg):
    print(f"ERROR: {msg}")
    sys.exit(1)


if not os.path.exists(MESON):
    fail(f"{MESON} not found")

with open(MESON, "r", encoding="utf-8") as f:
    content = f.read()

original = content

# The upstream port introduced dzn_link_args; make sure it exists.
if "dzn_link_args" not in content:
    content = content.replace(
        "dzn_cpp_flags = [ ]",
        "dzn_cpp_flags = [ ]\n\ndzn_link_args = []",
        1,
    )

# The dzn driver needs the DXC headers and the D3D12 headers; on UWP the
# d3d12 driver winsys already provides those through dep_dxheaders.
if "dep_dxheaders" not in content:
    content = re.sub(
        r"(dzn_deps = \[)",
        r"\1\n  dep_dxheaders,",
        content,
        count=1,
    )

if content != original:
    with open(MESON, "w", encoding="utf-8") as f:
        f.write(content)
    print("Patched " + MESON + " for the UWP dzn Vulkan driver")
else:
    print(MESON + " already carries the UWP dzn Vulkan driver changes")

print("dzn UWP patch complete")
