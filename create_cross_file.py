"""
Write the Meson CROSS file for the UWP build.

Why a cross file and not a native file?
--------------------------------------
The SternXD/meson fork adds UWP support through `MachineInfo.is_uwp()`, which
is only true when the *host* machine info carries `subsystem = 'uwp'`.

Meson reads the `[host_machine]` section from a CROSS file only. In
`mesonbuild/environment.py` the native file is parsed for binaries and
options, but `machines.host` is only populated from the cross file:

    if self.coredata.cross_files:
        config = machinefile.parse_machine_files(self.coredata.cross_files, ...)
        if 'host_machine' in config:
            machines.host = MachineInfo.from_literal(config['host_machine'])

So a `[host_machine] subsystem = 'uwp'` section in a native file is silently
ignored. The consequences are exactly what run 47952849933 showed:

  * `is_uwp()` was false, so the Ninja backend did not add /APPCONTAINER
  * the default winlibs stayed the desktop ones (kernel32.lib, user32.lib,
    gdi32.lib, ...) instead of WindowsApp.lib
  * but /DWINAPI_FAMILY=WINAPI_FAMILY_APP was still applied (from the
    [built-in options] c_args/cpp_args), so <windows.h> turned VirtualAlloc
    into an inline that calls VirtualAllocFromApp
  * that symbol lives in the api-ms-win-core-memory-l1-1-1 API set, which is
    not in the desktop kernel32.lib, hence:
        error LNK2019: unresolved external symbol __imp_VirtualAllocFromApp

Using a cross file makes `is_uwp()` true, which gives us /APPCONTAINER and
WindowsApp.lib, i.e. exactly the import set the reference UWP DLLs have
(api-ms-win-core-* API sets, no kernel32.dll).

The fork's own unit test ("test cases/unit/140 uwp feature check/uwp.ini")
and its Windows CI job (`--cross arm64cl.txt --cross-only`) use a cross file
for exactly this reason.

Being a cross build also means Meson will not try to run the produced host
binaries, which is what we want for an AppContainer target.

Usage: python create_cross_file.py [winrt_include_dir]

NOTE: meson REPLACES (not appends to) the c_args/cpp_args option when it is
given on the command line, so repeated c_args entries on the CLI keep only
the last value. The [built-in options] section of a machine file is the
reliable way to pass an ARRAY of compiler arguments.
"""

import os
import sys

winrt_include = sys.argv[1] if len(sys.argv) > 1 else ""

base_args = [
    "/DWINAPI_FAMILY=WINAPI_FAMILY_APP",
    "/D_XBOX_UWP",
    "/D_WIN32_WINNT=0x0A00",
    "/DSEM_FAILCRITICALERRORS=1",
    "/DHAVE_DBGHELP=0",
    # The C++/WinRT headers (winrt/base.h) include <experimental/coroutine>,
    # which recent MSVC toolchains reject with
    #   error STL1011: The /await compiler option, <experimental/coroutine>,
    #   ... are deprecated by Microsoft and will be REMOVED SOON.
    # The diagnostic names this macro as the way to suppress it.
    "/D_SILENCE_EXPERIMENTAL_COROUTINE_DEPRECATION_WARNINGS",
]

if winrt_include:
    base_args.append(f"/I{winrt_include}")

base_args += [
    "/wd4189", "/wd4267", "/wd4996", "/wd4146", "/wd4244", "/wd4389",
    "/wd4838", "/wd4302", "/wd4018", "/wd4056", "/wd4305", "/wd4351",
    "/wd4756", "/wd4800", "/wd4291", "/wd4624", "/wd4309", "/wd5105",
]


def meson_array(items):
    return "[" + ", ".join(f"'{item}'" for item in items) + "]"


# /APPCONTAINER marks the produced image as an AppContainer (UWP) binary:
# it sets IMAGE_DLLCHARACTERISTICS_APPCONTAINER (0x1000) in the PE header
# and makes the loader enforce the app-container restrictions.
#
# The Meson UWP fork adds it in the *Ninja* backend only
# (mesonbuild/backend/ninjabackend.py:3637-3639).  The VS backend does not,
# so when building with --backend=vs the flag has to be passed explicitly
# through the link args.  Without it the DLLs load on the desktop but are
# rejected by the UWP host.
link_args = [
    "/APPCONTAINER",
]


cross_file_content = f"""[binaries]
c = 'cl'
cpp = 'cl'
ar = 'lib'
ld = 'link'

[host_machine]
system = 'windows'
subsystem = 'uwp'
cpu_family = 'x86_64'
cpu = 'x86_64'
endian = 'little'

[built-in options]
c_args = {meson_array(base_args)}
cpp_args = {meson_array(base_args)}
c_link_args = {meson_array(link_args)}
cpp_link_args = {meson_array(link_args)}
"""

with open("cross-file.txt", "w", encoding="utf-8") as f:
    f.write(cross_file_content)

print("Cross file created (UWP subsystem)")
if winrt_include:
    print(f"C++/WinRT include dir: {winrt_include}")
