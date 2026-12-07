import os

file_path = "src/gallium/meson.build"
if not os.path.exists(file_path):
    print(f"File not found: {file_path}")
    exit(1)

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

if 'WINAPI_FAMILY' not in content:
    old = """if with_platform_windows
  if with_opengl
    subdir('frontends/wgl')
    if with_gallium_d3d12
      subdir('winsys/d3d12/wgl')
    else
      winsys_d3d12_wgl = declare_dependency()
    endif
    subdir('targets/wgl')
    subdir('targets/libgl-gdi')
  endif
endif"""
    new = """if with_platform_windows and not meson.get_compiler('c').has_define('WINAPI_FAMILY')
  if with_opengl
    subdir('frontends/wgl')
    if with_gallium_d3d12
      subdir('winsys/d3d12/wgl')
    else
      winsys_d3d12_wgl = declare_dependency()
    endif
    subdir('targets/wgl')
    subdir('targets/libgl-gdi')
  endif
endif"""
    if old in content:
        content = content.replace(old, new)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        print("Patched gallium/meson.build WGL section for UWP")
    else:
        print("WGL block pattern not found exactly, trying looser match")
        content = content.replace(
            "if with_platform_windows\n  if with_opengl\n    subdir('frontends/wgl')",
            "if with_platform_windows and not meson.get_compiler('c').has_define('WINAPI_FAMILY')\n  if with_opengl\n    subdir('frontends/wgl')"
        )
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        print("Patched gallium/meson.build WGL section (loose) for UWP")
else:
    print("gallium/meson.build already patched")
