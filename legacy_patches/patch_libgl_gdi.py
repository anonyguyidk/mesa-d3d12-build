import re
import os

file_path = "src/gallium/targets/libgl-gdi/meson.build"
if not os.path.exists(file_path):
    print(f"File not found: {file_path}")
    exit(1)

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# The pattern is the libopengl32 = shared_library( call
if 'libopengl32 = shared_library(' in content and 'WINAPI_FAMILY' not in content:
    # Wrap the entire shared_library call and subsequent usages in a conditional
    shared_lib_idx = content.find('libopengl32 = shared_library(')
    if shared_lib_idx == -1:
        print("Could not find shared_library call")
        exit(1)
    
    # Insert conditional before the shared_library call
    content = content[:shared_lib_idx] + "if not meson.get_compiler('c').has_define('WINAPI_FAMILY')\n" + content[shared_lib_idx:]
    shared_lib_idx += len("if not meson.get_compiler('c').has_define('WINAPI_FAMILY')\n")
    
    # Find the end of the shared_library call and all subsequent lines that use libgallium_wgl
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if 'libopengl32 = shared_library(' in line:
            paren_count = 0
            shared_lib_end_line = -1
            for j in range(i, len(lines)):
                paren_count += lines[j].count('(')
                paren_count -= lines[j].count(')')
                if paren_count == 0 and j >= i:
                    shared_lib_end_line = j
                    break
            
            if shared_lib_end_line != -1:
                # Find all subsequent non-empty lines that reference libgallium_wgl or libgallium_wgl_build_dir
                k = shared_lib_end_line + 1
                while k < len(lines):
                    stripped = lines[k].strip()
                    # Skip empty lines and comments
                    if not stripped or stripped.startswith('#'):
                        k += 1
                        continue
                    # Check if this line uses libgallium_wgl
                    if 'libgallium_wgl' in lines[k]:
                        k += 1
                    else:
                        break
                lines.insert(k, 'endif')
            break
    content = '\n'.join(lines)
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Patched libgl-gdi meson.build for UWP")
else:
    print("libgl-gdi meson.build already patched or pattern not found")
