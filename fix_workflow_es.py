with open(".github/workflows/build-mesa.yml", "r", encoding="utf-8") as f:
    content = f.read()

# Replace ES1 API patch step
old_es1 = '''    - name: Patch ES2 API meson.build for UWP
      shell: python
      run: |
        import re
        file_path = "mesa/src/mesa/glapi/es2api/meson.build"
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        if 'es2api = library(' in content and 'WINAPI_FAMILY' not in content:
            content = re.sub(
                r'(es2api = library\\()',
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
            print("Patched ES2 API meson.build for UWP")
        else:
            print("ES2 API meson.build already patched or pattern not found")'''

new_es1 = '''    - name: Patch ES2 API meson.build for UWP
      shell: pwsh
      run: |
        cd mesa
        python patch_es2api.py

    - name: Patch ES1 API meson.build for UWP
      shell: pwsh
      run: |
        cd mesa
        python patch_es1api.py'''

if old_es1 in content:
    content = content.replace(old_es1, new_es1)
    print("Replaced old ES1/ES2 patch steps")
else:
    print("Old ES1/ES2 patch steps not found")

# Also need to copy the patch_es1api.py and patch_es2api.py to mesa in the "Copy patch scripts to mesa" step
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
        Copy-Item "patch_libgl_gdi.py" "mesa/patch_libgl_gdi.py"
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
        Copy-Item "patch_es1api.py" "mesa/patch_es1api.py"
        Copy-Item "patch_es2api.py" "mesa/patch_es2api.py"
        Copy-Item "create_native_file.py" "mesa/create_native_file.py"
        Write-Host "Copied patch scripts"'''

content = content.replace(old_copy, new_copy)

with open(".github/workflows/build-mesa.yml", "w", encoding="utf-8") as f:
    f.write(content)

print("Updated workflow for ES1/ES2 patches")
