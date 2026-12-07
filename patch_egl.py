import re
import os

file_path = "src/egl/meson.build"
if not os.path.exists(file_path):
    print(f"File not found: {file_path}")
    exit(1)

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

if 'WINAPI_FAMILY' not in content:
    # Guard ALL libgallium_wgl references
    content = content.replace(
        'if with_platform_windows\n  link_for_egl += libgallium_wgl\nendif',
        "if with_platform_windows and not meson.get_compiler('c').has_define('WINAPI_FAMILY')\n  link_for_egl += libgallium_wgl\nendif"
    )
    
    # Guard the elif with_platform_windows block that uses libgallium_wgl (line ~152-160)
    content = content.replace(
        'elif with_platform_windows\n  c_args_for_egl += [\n    \'-DEGLAPI=\', \'-DPUBLIC=\'\n  ]\n  files_egl += files(\'drivers/wgl/egl_wgl.c\')\n  files_egl += main_dispatch_h\n  incs_for_egl += [inc_wgl, inc_gallium, inc_gallium_aux, inc_mesa]\n  link_for_egl += libgallium_wgl\n\nelse\n  error(\'No EGL driver available.\')\nendif',
        "elif with_platform_windows and not meson.get_compiler('c').has_define('WINAPI_FAMILY')\n  c_args_for_egl += [\n    '-DEGLAPI=', '-DPUBLIC='\n  ]\n  files_egl += files('drivers/wgl/egl_wgl.c')\n  files_egl += main_dispatch_h\n  incs_for_egl += [inc_wgl, inc_gallium, inc_gallium_aux, inc_mesa]\n  link_for_egl += libgallium_wgl\n\nelse\n  # UWP: no EGL driver available, skip\nendif"
    )
    
    # Wrap everything from libegl = shared_library to end of file in UWP guard
    if 'libegl = shared_library(' in content:
        idx = content.find('libegl = shared_library(')
        content = content[:idx] + "if not meson.get_compiler('c').has_define('WINAPI_FAMILY')\n" + content[idx:] + "\nendif\n"
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Patched EGL meson.build for UWP")
else:
    print("EGL meson.build already patched")
