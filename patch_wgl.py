import re
import os

file_path = "src/gallium/targets/wgl/meson.build"
if not os.path.exists(file_path):
    print(f"File not found: {file_path}")
    exit(1)

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# The pattern is the libgallium_wgl = shared_library( call
if 'libgallium_wgl = shared_library(' in content and 'WINAPI_FAMILY' not in content:
    # First, wrap the link_with array modification to conditionally remove libwsgdi
    # Find the link_with section and modify it
    link_with_pattern = r'(link_with\s*:\s*\[[^\]]*libwsgdi[^\]]*\])'
    match = re.search(link_with_pattern, content, re.DOTALL)
    if match:
        old_link_with = match.group(1)
        # Replace with conditional
        new_link_with = '''if meson.get_compiler('c').has_define('WINAPI_FAMILY')
    link_with : [
      libgallium, libglsl, libmesa, libglapi_bridge, libglapi, libgalliumvl_stub,
    ],
else
    link_with : [
      libgallium, libglsl, libmesa, libwsgdi, libglapi_bridge, libglapi, libgalliumvl_stub,
    ],
endif'''
        content = content.replace(old_link_with, new_link_with)
        print("Patched WGL link_with for UWP")
    
    # Then wrap the entire shared_library call in a conditional
    content = re.sub(
        r'(libgallium_wgl = shared_library\()',
        r"if not meson.get_compiler('c').has_define('WINAPI_FAMILY')\n\1",
        content,
        count=1
    )
    # Find the closing ) for the shared_library call and add endif after it
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if 'libgallium_wgl = shared_library(' in line:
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
    print("Patched WGL meson.build for UWP")
else:
    print("WGL meson.build already patched or pattern not found")
