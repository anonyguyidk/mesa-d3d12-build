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

# Find the VS_FIXEDFILEINFO block - search entire file for the #if before VS_FIXEDFILEINFO
if "VS_FIXEDFILEINFO" in content and "WINAPI_FAMILY" not in content:
    # Find the #if line that precedes VS_FIXEDFILEINFO
    idx_vs = content.find("VS_FIXEDFILEINFO")
    # Search backwards from VS_FIXEDFILEINFO for the #if
    search_text = content[:idx_vs]
    idx_if = search_text.rfind('#if defined(_WIN32) && !defined(_GAMING_XBOX)')
    
    if idx_if != -1:
        old_line = '#if defined(_WIN32) && !defined(_GAMING_XBOX)'
        new_line = '#if defined(_WIN32) && !defined(_GAMING_XBOX) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)'
        
        # Replace that specific occurrence
        before = content[:idx_if]
        middle = content[idx_if:idx_if + len(old_line)].replace(old_line, new_line)
        after = content[idx_if + len(old_line):]
        content = before + middle + after
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        print("Patched dxil_validator.cpp for UWP")
    else:
        print(f"Could not find #if line before VS_FIXEDFILEINFO")
        # Debug: show what's around VS_FIXEDFILEINFO
        start = max(0, idx_vs - 1000)
        print(f"Context: {repr(content[start:idx_vs+100])}")
        exit(1)
else:
    print("dxil_validator.cpp already patched or VS_FIXEDFILEINFO not found")

print("Done patching dxil_validator.cpp")
