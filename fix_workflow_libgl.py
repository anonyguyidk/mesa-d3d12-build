with open(".github/workflows/build-mesa.yml", "r", encoding="utf-8") as f:
    content = f.read()

# Replace the libgl-gdi patch step to use the script
old_libgl = '''    - name: Patch libgl-gdi meson.build for UWP
      shell: python
      run: |
        import re
        file_path = "mesa/src/gallium/targets/libgl-gdi/meson.build"
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        if 'libgl_gdi = library(' in content and 'WINAPI_FAMILY' not in content:
            content = re.sub(
                r'(libgl_gdi = library\\()',
                r'if not meson.get_compiler(\\'c\\').has_define(\\'WINAPI_FAMILY\\')\\n\\1',
                content,
                count=1
            )
            lines = content.split('\\n')
            for i, line in enumerate(lines):
                if 'install:' in line and i > 0:
                    for j in range(i, min(len(lines), i + 20)):
                        if ')' in lines[j] and lines[j].strip() == ')':
                            lines.insert(j + 1, 'endif')
                            break
                    break
            content = '\\n'.join(lines)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            print("Patched libgl-gdi meson.build for UWP")
        else:
            print("libgl-gdi meson.build already patched or pattern not found")'''

new_libgl = '''    - name: Patch libgl-gdi meson.build for UWP
      shell: pwsh
      run: |
        cd mesa
        python patch_libgl_gdi.py'''

if old_libgl in content:
    content = content.replace(old_libgl, new_libgl)
    print("Replaced old libgl-gdi patch step")
else:
    print("Old libgl-gdi patch step not found")

# Also need to copy the patch_libgl_gdi.py to mesa in the "Copy patch scripts to mesa" step
old_copy = '''    - name: Copy patch scripts to mesa
      shell: pwsh
      run: |
        Copy-Item "patch_d3d12_screen.py" "mesa/patch_d3d12_screen.py"
        Copy-Item "patch_d3d12_cache.py" "mesa/patch_d3d12_cache.py"
        Copy-Item "patch_d3d12_screen_cache.py" "mesa/patch_d3d12_screen_cache.py"
        Copy-Item "patch_dxil_validator.py" "mesa/patch_dxil_validator.py"
        Copy-Item "patch_u_debug_symbol.py" "mesa/patch_u_debug_symbol.py"
        Copy-Item "patch_gdi_winsys.py" "mesa/patch_gdi_winsys.py"
        Copy-Item "patch_wgl.py" "mesa/patch_wgl.py"
        Copy-Item "create_native_file.py" "mesa/create_native_file.py"
        Write-Host "Copied patch scripts"'''

new_copy = '''    - name: Copy patch scripts to mesa
      shell: pwsh
      run: |
        Copy-Item "patch_d3d12_screen.py" "mesa/patch_d3d12_screen.py"
        Copy-Item "patch_d3d12_cache.py" "mesa/patch_d3d12_cache.py"
        Copy-Item "patch_d3d12_screen_cache.py" "mesa/patch_d3d12_screen_cache.py"
        Copy-Item "patch_dxil_validator.py" "mesa/patch_dxil_validator.py"
        Copy-Item "patch_u_debug_symbol.py" "mesa/patch_u_debug_symbol.py"
        Copy-Item "patch_gdi_winsys.py" "mesa/patch_gdi_winsys.py"
        Copy-Item "patch_wgl.py" "mesa/patch_wgl.py"
        Copy-Item "patch_libgl_gdi.py" "mesa/patch_libgl_gdi.py"
        Copy-Item "create_native_file.py" "mesa/create_native_file.py"
        Write-Host "Copied patch scripts"'''

content = content.replace(old_copy, new_copy)

with open(".github/workflows/build-mesa.yml", "w", encoding="utf-8") as f:
    f.write(content)

print("Updated workflow for libgl-gdi patch")
