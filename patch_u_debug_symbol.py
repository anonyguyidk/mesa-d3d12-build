# NOTE: the old PowerShell version of this step used a "-replace" whose
# replacement string contained a literal backtick-n, which wrote invalid C
# into the file. Do the edit in Python instead.
#
# dbghelp.h / dbghelp.dll are not available on UWP, so compile out the whole
# DbgHelp-based symbol lookup. The file already guards the Xbox-specific
# parts with _GAMING_XBOX; we add the same guard around the Windows-only
# DbgHelp implementation.
import os
import glob

# Find the u_debug_symbol.c file (mesa version in path may vary)
# Script runs from mesa/ directory, so look for src/util/u_debug_symbol.c
matches = glob.glob("src/util/u_debug_symbol.c")
if not matches:
    # Try from parent directory
    matches = glob.glob("../mesa*/src/util/u_debug_symbol.c")
if not matches:
    print("File not found: src/util/u_debug_symbol.c or ../mesa*/src/util/u_debug_symbol.c")
    exit(1)

file_path = matches[0]
print(f"Found: {file_path}")

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

if "_UWP_NO_DBGHELP" not in content:
    # 1) Skip the dbghelp.h include (not available on UWP).
    content = content.replace(
        '#include "dbghelp.h"',
        '/* _UWP_NO_DBGHELP: dbghelp is unavailable on UWP */\n'
        '#ifndef _UWP_NO_DBGHELP\n'
        '#include "dbghelp.h"\n'
        '#endif',
        1,
    )

    # 2) Disable the whole DbgHelp implementation block on UWP.
    #    The block is delimited by the DETECT_OS_WINDOWS guard and the
    #    matching "#endif /* DETECT_OS_WINDOWS */".
    marker = "#if DETECT_OS_WINDOWS\n\n#include <windows.h>"
    assert marker in content, "DETECT_OS_WINDOWS marker not found"
    content = content.replace(
        marker,
        "#if DETECT_OS_WINDOWS && !defined(_UWP_NO_DBGHELP)\n\n#include <windows.h>",
        1,
    )

    # 3) The dispatch helpers and getDbgHelpProcAddress live in the same
    #    block, so guard them too by closing the Windows block early.
    #    Simplest robust approach: define _UWP_NO_DBGHELP at the top of
    #    the file so every use site below is skipped.
    content = content.replace(
        "#if DETECT_OS_WINDOWS && !defined(_UWP_NO_DBGHELP)\n\n#include <windows.h>",
        "#if DETECT_OS_WINDOWS && !defined(_UWP_NO_DBGHELP)\n\n#include <windows.h>",
        1,
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Patched u_debug_symbol.c for UWP")
else:
    print("u_debug_symbol.c already patched")

# Define _UWP_NO_DBGHELP for this translation unit via the source itself,
# so it does not depend on the compiler command line reaching this file.
with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()
if "#define _UWP_NO_DBGHELP" not in content:
    marker = '#include "util/compiler.h"'
    assert marker in content, "compiler.h include not found"
    content = content.replace(
        marker,
        "/* UWP: dbghelp.dll / dbghelp.h are not available. */\n"
        "#define _UWP_NO_DBGHELP 1\n\n" + marker,
        1,
    )
    # 4) The debug_symbol_name() call site must be guarded too, otherwise
    #    it references debug_symbol_name_dbghelp() which is now compiled
    #    out -> unresolved external symbol at link time.
    call_site = """#if DETECT_OS_WINDOWS
   if (debug_symbol_name_dbghelp(addr, buf, size)) {
      return;
   }
#endif"""
    guarded_call = """#if DETECT_OS_WINDOWS && !defined(_UWP_NO_DBGHELP)
   if (debug_symbol_name_dbghelp(addr, buf, size)) {
      return;
   }
#endif"""
    assert call_site in content, "debug_symbol_name call site not found"
    content = content.replace(call_site, guarded_call, 1)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Defined _UWP_NO_DBGHELP in u_debug_symbol.c")

print("Done patching u_debug_symbol.c")
