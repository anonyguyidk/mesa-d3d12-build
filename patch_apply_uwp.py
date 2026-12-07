"""
Apply the upstream Mesa UWP port to the Mesa source tree.

This wraps the upstream patch (veroxsity/mesa-uwp, commit
b15fd09 "UWP: Add support for UWP and Xbox compatibility") which was generated
against stock Mesa 26.2.0 (base commit 9f0a761 "VERSION: bump for 26.2.0").

The patch contains 63 files and, crucially, all of the _XBOX_UWP compile
guards across the 17 files that need them (WGL frontend, D3D12 driver,
sw/gdi winsys, util, EGL, dzn vulkan driver, ...). It also carries the
uwp_util WinRT helper and the UWP GDI shim.

It is applied with `git apply` because the patch was produced with git and
carries full context; a plain unified-diff parser is not used. `git apply`
works fine outside a git repository, so the Mesa tarball does not need to be
turned into a checkout first.

The script can be run either from the repository root (where the Mesa tree
is in ./mesa) or from inside the Mesa tree itself.
"""

import os
import subprocess
import sys

PATCH_NAME = "upstream-uwp-port.patch"


def fail(msg):
    print(f"ERROR: {msg}")
    sys.exit(1)


def find_paths():
    """Return (mesa_root, patch_path) for the current layout."""
    here = os.path.abspath(os.getcwd())
    script_dir = os.path.dirname(os.path.abspath(__file__))

    mesa_candidates = [
        os.path.join(here, "mesa"),
        here,
        os.path.join(os.path.dirname(here), "mesa"),
    ]
    mesa_root = None
    for cand in mesa_candidates:
        if os.path.isfile(os.path.join(cand, "meson.build")) and \
           os.path.isdir(os.path.join(cand, "src")):
            mesa_root = cand
            break
    if mesa_root is None:
        fail("could not locate the Mesa source tree "
             "(expected ./mesa/meson.build or ./meson.build next to src/)")

    patch_candidates = [
        os.path.join(here, "uwp_port_files", PATCH_NAME),
        os.path.join(here, PATCH_NAME),
        os.path.join(os.path.dirname(mesa_root), "uwp_port_files", PATCH_NAME),
        os.path.join(script_dir, "uwp_port_files", PATCH_NAME),
        os.path.join(script_dir, PATCH_NAME),
    ]
    patch_path = None
    for cand in patch_candidates:
        if os.path.isfile(cand):
            patch_path = cand
            break
    if patch_path is None:
        fail(f"could not locate {PATCH_NAME}")

    return mesa_root, patch_path


mesa_root, patch_path = find_paths()
print(f"Mesa tree: {mesa_root}")
print(f"Upstream patch: {patch_path}")

def apply_with_python(patch_path, mesa_root):
    """Apply the patch with a small pure-Python unified-diff applier.

    Used as a fallback: the Windows git build rejects the empty-file entry in
    the upstream patch ("git diff header lacks filename information when
    removing 1 leading pathname component"), and the exact behaviour varies
    between git versions. This applier only needs the hunks to match, which
    they do exactly because the patch was generated against stock Mesa 26.2.0.
    """
    with open(patch_path, "r", encoding="utf-8") as f:
        patch_lines = f.read().split("\n")

    files = []          # list of dicts: path, is_new, hunks
    current = None
    i = 0
    while i < len(patch_lines):
        line = patch_lines[i]
        if line.startswith("diff --git "):
            # a/path b/path
            parts = line.split(" ")
            old_path = parts[2][2:]
            new_path = parts[3][2:]
            current = {
                "old": old_path,
                "new": new_path,
                "is_new": False,
                "hunks": [],
            }
            files.append(current)
            i += 1
            continue
        if current is None:
            i += 1
            continue
        if line.startswith("new file mode"):
            current["is_new"] = True
            i += 1
            continue
        if line.startswith("deleted file mode"):
            current["is_delete"] = True
            i += 1
            continue
        if line.startswith("@@"):
            # @@ -old_start,old_count +new_start,new_count @@ optional section
            header = line
            import re as _re
            m = _re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", header)
            if not m:
                i += 1
                continue
            old_start = int(m.group(1))
            i += 1
            body = []
            while i < len(patch_lines):
                bl = patch_lines[i]
                if bl.startswith("@@") or bl.startswith("diff --git "):
                    break
                if bl.startswith("\\"):
                    # "\ No newline at end of file"
                    i += 1
                    continue
                if bl == "" and i == len(patch_lines) - 1:
                    break
                body.append(bl)
                i += 1
            current["hunks"].append((old_start, body))
            continue
        i += 1

    applied = 0
    for entry in files:
        target_rel = entry["new"]
        if entry.get("is_delete"):
            target = os.path.join(mesa_root, target_rel)
            if os.path.exists(target):
                os.remove(target)
            applied += 1
            continue

        target = os.path.join(mesa_root, target_rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if entry["is_new"] or not os.path.exists(target):
            with open(target, "w", encoding="utf-8", newline="\n") as f:
                f.write("")
            original_lines = []
        else:
            with open(target, "r", encoding="utf-8", newline="") as f:
                original_lines = f.read().split("\n")
            if original_lines and original_lines[-1] == "":
                original_lines.pop()

        result = list(original_lines)
        # Apply the hunks from the bottom up so the earlier offsets stay valid.
        for old_start, body in reversed(entry["hunks"]):
            old_chunk = [l[1:] for l in body if l.startswith((" ", "-"))]
            new_chunk = [l[1:] for l in body if l.startswith((" ", "+"))]
            start = old_start - 1
            actual = result[start:start + len(old_chunk)]
            if actual != old_chunk:
                # Try to locate the context nearby (tolerate small offsets).
                found = None
                for delta in range(1, 200):
                    for cand in (start - delta, start + delta):
                        if cand < 0:
                            continue
                        if result[cand:cand + len(old_chunk)] == old_chunk:
                            found = cand
                            break
                    if found is not None:
                        break
                if found is None:
                    raise RuntimeError(
                        f"context mismatch in {target_rel} at line {old_start}"
                    )
                start = found
            result[start:start + len(old_chunk)] = new_chunk

        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(result))
            if result:
                f.write("\n")
        applied += 1

    print(f"Upstream UWP port applied with the built-in applier ({applied} files)")
    return applied


# Try a plain apply first; if it fails because parts are already applied,
# fall back to a 3-way merge and finally to the built-in applier.
check = subprocess.run(
    ["git", "apply", "--check", os.path.abspath(patch_path)],
    cwd=mesa_root, capture_output=True, text=True,
)
if check.returncode == 0:
    subprocess.run(
        ["git", "apply", os.path.abspath(patch_path)],
        cwd=mesa_root, check=True,
    )
    print("Upstream UWP port applied cleanly (git apply)")
else:
    print("git apply --check failed:")
    print(check.stderr.strip()[:2000])
    merge = subprocess.run(
        ["git", "apply", "--3way", os.path.abspath(patch_path)],
        cwd=mesa_root, capture_output=True, text=True,
    )
    if merge.returncode == 0:
        print("Upstream UWP port applied (git apply --3way)")
    else:
        print("git apply --3way failed:")
        print(merge.stderr.strip()[:2000])
        print("Falling back to the built-in applier")
        apply_with_python(patch_path, mesa_root)

# The upstream patch only adds the `uwp` project option usage
# (with_uwp = get_option('uwp')); the option itself has to exist in
# meson.options, otherwise meson fails with "Unknown option: uwp".
meson_options = os.path.join(mesa_root, "meson.options")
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

# Sanity check: the ported tree must have the UWP GDI shim and the
# _XBOX_UWP guards, otherwise the build would silently fall back to the
# desktop code paths.
checks = [
    (os.path.join(mesa_root, "src/gallium/winsys/uwp/gdi_uwp.cpp"), "UWP GDI shim"),
    (os.path.join(mesa_root, "src/util/uwp_util.cpp"), "WinRT helper"),
    (os.path.join(mesa_root, "src/gallium/drivers/d3d12/d3d12_screen.cpp"), "d3d12_screen.cpp"),
]
for path, label in checks:
    if not os.path.isfile(path):
        fail(f"verification failed: {label} is missing ({path})")

with open(os.path.join(mesa_root, "src/gallium/drivers/d3d12/d3d12_screen.cpp"),
          "r", encoding="utf-8") as f:
    if "_XBOX_UWP" not in f.read():
        fail("verification failed: the _XBOX_UWP guards are missing from d3d12_screen.cpp")

print("Upstream UWP port applied successfully")
