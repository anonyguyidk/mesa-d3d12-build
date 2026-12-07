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
    # First, find the link_with array and replace it with a variable reference
    shared_lib_idx = content.find('libgallium_wgl = shared_library(')
    if shared_lib_idx == -1:
        print("Could not find shared_library call")
        exit(1)
    
    # Find the link_with array within the shared_library call
    link_with_pattern = r'(link_with\s*:\s*\[[^\]]*libwsgdi[^\]]*\],?)'
    match = re.search(link_with_pattern, content[shared_lib_idx:], re.DOTALL)
    if not match:
        print("Could not find link_with with libwsgdi")
        exit(1)
    
    old_link_with = match.group(1)
    
    # Check if it has a trailing comma
    has_trailing_comma = old_link_with.rstrip().endswith(',')
    
    # Create the conditional variable definition
    conditional_var = '''# UWP conditional link_with for libgallium_wgl
if meson.get_compiler('c').has_define('WINAPI_FAMILY')
  libgallium_wgl_link_with = [
    libgallium, libglsl, libmesa, libglapi_bridge, libglapi, libgalliumvl_stub,
  ]
else
  libgallium_wgl_link_with = [
    libgallium, libglsl, libmesa, libwsgdi, libglapi_bridge, libglapi, libgalliumvl_stub,
  ]
endif

'''
    
    # Insert the conditional variable definition before the shared_library call
    content = content[:shared_lib_idx] + conditional_var + content[shared_lib_idx:]
    
    # NOW find the link_with in the NEW content (after insertion)
    shared_lib_idx2 = content.find('libgallium_wgl = shared_library(', shared_lib_idx + len(conditional_var))
    if shared_lib_idx2 == -1:
        print("Could not find shared_library call after insertion")
        exit(1)
    
    match2 = re.search(link_with_pattern, content[shared_lib_idx2:], re.DOTALL)
    if not match2:
        print("Could not find link_with with libwsgdi after insertion")
        exit(1)
    
    link_with_start = shared_lib_idx2 + match2.start()
    link_with_end = shared_lib_idx2 + match2.end()
    
    # Replace the link_with array with the variable reference
    new_link_with = 'link_with : libgallium_wgl_link_with' + (',' if has_trailing_comma else '')
    content = content[:link_with_start] + new_link_with + content[link_with_end:]
    
    # Now wrap the entire shared_library call in a conditional
    shared_lib_idx3 = content.find('libgallium_wgl = shared_library(', shared_lib_idx2)
    if shared_lib_idx3 != -1:
        content = content[:shared_lib_idx3] + "if not meson.get_compiler('c').has_define('WINAPI_FAMILY')\n" + content[shared_lib_idx3:]
        shared_lib_idx3 += len("if not meson.get_compiler('c').has_define('WINAPI_FAMILY')\n")
        
        # Find the closing ) for the shared_library call and add endif after it
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if 'libgallium_wgl = shared_library(' in line:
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
