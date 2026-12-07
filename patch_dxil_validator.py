import os
import glob

# Find the dxil_validator.cpp file
matches = glob.glob("src/microsoft/compiler/dxil_validator.cpp")
if not matches:
    matches = glob.glob("../mesa*/src/microsoft/compiler/dxil_validator.cpp")
if not matches:
    print("File not found: src/microsoft/compiler/dxil_validator.cpp")
    exit(1)

file_path = matches[0]
print(f"Found: {file_path}")

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# Find the VS_FIXEDFILEINFO block - use a more flexible approach
# Look for the pattern around line 135
if "VS_FIXEDFILEINFO" in content and "WINAPI_FAMILY" not in content:
    # Replace the specific block
    old_block = '''#if defined(_WIN32) && !defined(_GAMING_XBOX)
   VS_FIXEDFILEINFO *version_info = nullptr;
   UINT version_info_size = 0;
   if (VerQueryValueA(version_data.data(), "\\\\", (void **)&version_info, &version_info_size)) {
      // ... version extraction ...
   }
#endif'''

    new_block = '''#if defined(_WIN32) && !defined(_GAMING_XBOX) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)
   VS_FIXEDFILEINFO *version_info = nullptr;
   UINT version_info_size = 0;
   if (VerQueryValueA(version_data.data(), "\\\\", (void **)&version_info, &version_info_size)) {
      // ... version extraction ...
   }
#endif'''

    if old_block in content:
        content = content.replace(old_block, new_block)
        print("Patched dxil_validator.cpp for UWP (old_block matched)")
    else:
        # Try with different indentation
        old_block2 = '''#if defined(_WIN32) && !defined(_GAMING_XBOX)
   VS_FIXEDFILEINFO *version_info = nullptr;
   UINT version_info_size = 0;
   if (VerQueryValueA(version_data.data(), "\\\\", (void **)&version_info, &version_info_size)) {
      // ... version extraction ...
   }
#endif'''

        if old_block2 in content:
            content = content.replace(old_block2, new_block)
            print("Patched dxil_validator.cpp for UWP (old_block2 matched)")
        else:
            # Print context around VS_FIXEDFILEINFO for debugging
            idx = content.find("VS_FIXEDFILEINFO")
            if idx > 0:
                start = max(0, idx - 200)
                end = min(len(content), idx + 300)
                print("Context around VS_FIXEDFILEINFO:")
                print(repr(content[start:end]))
            print("Could not find exact block to patch")
            exit(1)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
else:
    print("dxil_validator.cpp already patched or VS_FIXEDFILEINFO not found")

print("Done patching dxil_validator.cpp")
