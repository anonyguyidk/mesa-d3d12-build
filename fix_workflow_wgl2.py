with open(".github/workflows/build-mesa.yml", "r", encoding="utf-8") as f:
    content = f.read()

# Replace the OLD inline WGL patch step (the one that's still in the YAML)
old_wgl = '''    - name: Patch WGL meson.build for UWP
      shell: python
      run: |
        import re
        file_path = "mesa/src/gallium/targets/wgl/meson.build"
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        if 'wgl = library(' in content and 'WINAPI_FAMILY' not in content:
            content = re.sub(
                r'(wgl = library\\()',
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
            print("Patched WGL meson.build for UWP")
        else:
            print("WGL meson.build already patched or pattern not found")'''

new_wgl = '''    - name: Patch WGL meson.build for UWP
      shell: pwsh
      run: |
        cd mesa
        python patch_wgl.py'''

if old_wgl in content:
    content = content.replace(old_wgl, new_wgl)
    print("Replaced old WGL patch step")
else:
    print("Old WGL patch step not found - checking what's there...")
    # Find the WGL step
    import re
    match = re.search(r'Patch WGL meson.build for UWP.*?(?=\n    - name:)', content, re.DOTALL)
    if match:
        print("Found:", repr(match.group(0)[:200]))

with open(".github/workflows/build-mesa.yml", "w", encoding="utf-8") as f:
    f.write(content)

print("Updated workflow")
