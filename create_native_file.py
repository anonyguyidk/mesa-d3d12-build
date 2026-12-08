"""
Write the Meson native file for the UWP build.

The `subsystem = 'uwp'` entry in [host_machine] is what activates the UWP
support in the SternXD/meson fork:

  * MachineInfo.is_uwp() becomes true
  * the VS/Ninja backends link with /APPCONTAINER
  * the default winlibs become WindowsApp.lib instead of the desktop libs
  * /DWINAPI_FAMILY=WINAPI_FAMILY_APP is injected automatically

We still pass WINAPI_FAMILY explicitly so the build keeps working with
upstream Meson, and we add /D_XBOX_UWP because that is the marker macro the
upstream Mesa UWP port (veroxsity/mesa-uwp, commit b15fd09) uses to select
its AppContainer code paths.

Usage: python create_native_file.py [winrt_include_dir]

NOTE: meson REPLACES (not appends to) the c_args/cpp_args option when it is
given on the command line, so repeated c_args entries on the CLI keep only
the last value. The [built-in options] section of a native file is the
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


native_file_content = f"""[binaries]
c = 'cl'
cpp = 'cl'
ar = 'lib'
ld = 'link'
exe_wrapper = ''

[host_machine]
system = 'windows'
subsystem = 'uwp'
cpu_family = 'x86_64'
cpu = 'x86_64'
endian = 'little'

[built-in options]
c_args = {meson_array(base_args)}
cpp_args = {meson_array(base_args)}
"""

with open("native-file.txt", "w", encoding="utf-8") as f:
    f.write(native_file_content)

print("Native file created (UWP subsystem)")
if winrt_include:
    print(f"C++/WinRT include dir: {winrt_include}")
