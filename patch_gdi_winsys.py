import re
import os

# The script runs from the mesa/ directory
file_path = "src/gallium/winsys/sw/gdi/meson.build"
if not os.path.exists(file_path):
    print(f"File not found: {file_path}")
    exit(1)

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# The actual pattern is libwsgdi = static_library(
if 'libwsgdi = static_library(' in content and 'WINAPI_FAMILY' not in content:
    content = re.sub(
        r'(libwsgdi = static_library\()',
        r'if not meson.get_compiler(\'c\').has_define(\'WINAPI_FAMILY\')\n\1',
        content,
        count=1
    )
    # Find the closing ) for the static_library call and add endif after it
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if 'libwsgdi = static_library(' in line:
            # Find the matching closing paren
            paren_count = 0
            for j in range(i, len(lines)):
                paren_count += lines[j].count('(')
                paren_count -= lines[j].count(')')
                if paren_count == 0 and j >= i:
                    lines.insert(j + 1, 'endif')
                    break
            break
    content = '\n'.join(lines)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Patched GDI winsys meson.build for UWP")
else:
    print("GDI winsys meson.build already patched or pattern not found")
