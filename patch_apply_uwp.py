"""
Apply the upstream Mesa UWP port to the downloaded Mesa source tree.

This wraps the upstream patch (veroxsity/mesa-uwp, commit
b15fd09 "UWP: Add support for UWP and Xbox compatibility") which was generated
against stock Mesa 26.2.0 (base commit 9f0a761 "VERSION: bump for 26.2.0").

The patch contains 63 files and, crucially, all of the _XBOX_UWP compile
guards across the 17 files that need them (WGL frontend, D3D12 driver,
sw/gdi winsys, util, EGL, dzn vulkan driver, ...). It also carries the
uwp_util WinRT helper and the UWP GDI shim.

It is applied with `git apply` because the patch was produced with git and
contains binary-safe context; a plain unified-diff parser is not used.
"""

import os
import shutil
import subprocess
import sys

PATCH = os.path.join("uwp_port_files", "upstream-uwp-port.patch")
MESA_DIR = "mesa"


def fail(msg):
    print(f"ERROR: {msg}")
    sys.exit(1)


if not os.path.exists(PATCH):
    fail(f"{PATCH} not found")

if not os.path.isdir(MESA_DIR):
    fail(f"{MESA_DIR} directory not found - run from the repository root")

print(f"Applying upstream UWP port from {PATCH}")

# `git apply` needs a git repository (or --unsafe-paths outside one). The Mesa
# tarball is not a git checkout, so initialise a throwaway one purely so that
# git apply can validate and apply the patch.
if not os.path.isdir(os.path.join(MESA_DIR, ".git")):
    subprocess.run(["git", "init", "-q", MESA_DIR], check=True)
    # Make git apply work on a tree with no commits/index.
    subprocess.run(["git", "-C", MESA_DIR, "add", "-A", "-f"], check=True)
    subprocess.run(
        ["git", "-C", MESA_DIR, "-c", "user.email=build@local",
         "-c", "user.name=build", "commit", "-qm", "stock mesa"],
        check=True,
    )

# Try a plain apply first; if it fails because parts are already applied,
# fall back to a 3-way merge.
result = subprocess.run(
    ["git", "-C", MESA_DIR, "apply", "--check", os.path.abspath(PATCH)],
    capture_output=True, text=True,
)
if result.returncode == 0:
    subprocess.run(
        ["git", "-C", MESA_DIR, "apply", os.path.abspath(PATCH)],
        check=True,
    )
    print("Upstream UWP port applied cleanly (git apply)")
else:
    print("git apply --check failed, trying 3-way merge:")
    print(result.stderr.strip()[:2000])
    subprocess.run(
        ["git", "-C", MESA_DIR, "apply", "--3way", os.path.abspath(PATCH)],
        check=True,
    )
    print("Upstream UWP port applied (git apply --3way)")

# The upstream patch only adds the `uwp` project option usage
# (with_uwp = get_option('uwp')); the option itself has to exist in
# meson.options, otherwise meson fails with "Unknown options: uwp".
meson_options = os.path.join(MESA_DIR, "meson.options")
with open(meson_options, "r", encoding="utf-8") as f:
    content = f.read()

if "'uwp'" not in content:
    marker = "option(\n  'gallium-drivers',"
    if marker not in content:
        fail("could not find a place to add the 'uwp' option in meson.options")
    content = content.replace(
        marker,
        "option(\n"
        "  'uwp',\n"
        "  type : 'boolean',\n"
        "  value : false,\n"
        "  description : 'Build for the Universal Windows Platform (UWP) subsystem'\n"
        ")\n\n" + marker,
        1,
    )
    with open(meson_options, "w", encoding="utf-8") as f:
        f.write(content)
    print("Added the 'uwp' project option to meson.options")
else:
    print("The 'uwp' project option is already present in meson.options")

print("Upstream UWP port applied successfully")
