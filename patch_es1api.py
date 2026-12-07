import re
import os

file_path = "src/mesa/glapi/es1api/meson.build"
if not os.path.exists(file_path):
    print(f"File not found: {file_path}")
    exit(1)

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# The pattern is the libglesv1_cm = shared_library( call
if 'libglesv1_cm = shared_library(' in content and 'WINAPI_FAMILY' not in content:
    shared_lib_idx = content.find('libglesv1_cm = shared_library(')
    if shared_lib_idx == -1:
        print("Could not find shared_library call")
        exit(1)
    
    # Insert conditional before the shared_library call
    content = content[:shared_lib_idx] + "if not meson.get_compiler('c').has_define('WINAPI_FAMILY')\n" + content[shared_lib_idx:]
    shared_lib_idx += len("if not meson.get_compiler('c').has_define('WINAPI_FAMILY')\n")
    
    # Find the end of the shared_library call and all subsequent lines that use shared_glapi_lib or libglesv1_cm
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if 'libglesv1_cm = shared_library(' in line:
            paren_count = 0
            shared_lib_end_line = -1
            for j in range(i, len(lines)):
                paren_count += lines[j].count('(')
                paren_count -= lines[j].count(')')
                if paren_count == 0 and j >= i:
                    shared_lib_end_line = j
                    break
            
            if shared_lib_end_line != -1:
                k = shared_lib_end_line + 1
                while k < len(lines):
                    stripped = lines[k].strip()
                    if not stripped or stripped.startswith('#'):
                        k += 1
                        continue
                    # Include pkg.generate block if it uses libglesv1_cm
                    if 'shared_glapi_lib' in lines[k] or 'libglesv1_cm' in lines[k]:
                        k += 1
                    elif 'pkg.generate(' in lines[k]:
                        # Include entire pkg.generate block
                        k += 1
                        paren_count = 0
                        while k < len(lines):
                            paren_count += lines[k].count('(')
                            paren_count -= lines[k].count(')')
                            if paren_count == 0 and lines[k].count('(') > 0:
                                k += 1
                                break
                            k += 1
                    elif 'if with_symbols_check' in lines[k]:
                        # Include the entire test block
                        k += 1
                        while k < len(lines):
                            if 'endif' in lines[k] and lines[k].strip() == 'endif':
                                k += 1
                                break
                            k += 1
                    else:
                        break
                lines.insert(k, 'endif')
            break
    content = '\n'.join(lines)
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Patched ES1 API meson.build for UWP")
else:
    print("ES1 API meson.build already patched or pattern not found")
