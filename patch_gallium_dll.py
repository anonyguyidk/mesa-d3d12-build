import os

# Add a d3d12.dll shared library target to gallium/meson.build
file_path = "src/gallium/meson.build"
with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

if 'd3d12_uwp_dll' not in content:
    # Add at end of file
    dll_target = '''

# Custom D3D12 UWP DLL target
if with_gallium_d3d12 and with_platform_windows
d3d12_uwp_dll = shared_library(
  'd3d12_uwp',
  [],
  include_directories : [inc_include, inc_src, inc_gallium, inc_gallium_aux, inc_gallium_drivers, inc_util],
  link_whole : [libd3d12],
  link_with : [libmesa, libgallium, libglapi, libpipe_loader_static, libws_null, libwsgdi, libwsw],
  dependencies : [dep_dxheaders, idep_nir, idep_mesautil, idep_libdxil_compiler, dep_thread, dep_libdrm],
  name_prefix : '',
  name_suffix : 'dll',
  install : true,
)
endif
'''
    content += dll_target
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Added d3d12_uwp.dll target to gallium/meson.build")
else:
    print("d3d12_uwp.dll target already exists")
