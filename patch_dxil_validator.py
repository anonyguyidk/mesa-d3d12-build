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

# Find the VS_FIXEDFILEINFO block - use a simple approach
# Find VS_FIXEDFILEINFO and then search backwards for the #if
if "VS_FIXEDFILEINFO" in content and "WINAPI_FAMILY" not in content:
    idx = content.find("VS_FIXEDFILEINFO")
    # Search backwards up to 2000 chars for the #if line
    search_start = max(0, idx - 2000)
    search_area = content[search_start:idx]
    
    old_line = '#if defined(_WIN32) && !defined(_GAMING_XBOX)'
    new_line = '#if defined(_WIN32) && !defined(_GAMING_XBOX) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)'
    
    if old_line in search_area:
        # Replace the first occurrence in search_area
        before = content[:search_start]
        middle = search_area.replace(old_line, new_line, 1)
        after = content[idx:]
        content = before + middle + after
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        print("Patched dxil_validator.cpp for UWP")
    else:
        # Debug: print what we found
        print(f"Search area (last 500 chars): {repr(search_area[-500:])}")
        print("Could not find #if line to patch")
        exit(1)
else:
    print("dxil_validator.cpp already patched or VS_FIXEDFILEINFO not found")

print("Done patching dxil_validator.cpp")
