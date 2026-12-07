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

# Find the VS_FIXEDFILEINFO block - use the actual pattern from the file
# The block starts with "#if defined(_WIN32) && !defined(_GAMING_XBOX)"
# and contains VS_FIXEDFILEINFO usage with VerQueryValueW

if "VS_FIXEDFILEINFO" in content and "WINAPI_FAMILY" not in content:
    # Find the #if block that contains VS_FIXEDFILEINFO
    lines = content.split('\n')
    new_lines = []
    i = 0
    patched = False
    
    while i < len(lines):
        line = lines[i]
        
        # Look for the start of the block
        if '#if defined(_WIN32) && !defined(_GAMING_XBOX)' in line and i + 1 < len(lines):
            # Check if this block contains VS_FIXEDFILEINFO
            block_start = i
            # Find the matching #endif
            brace_count = 1
            j = i + 1
            block_has_vs_fixed = False
            while j < len(lines) and brace_count > 0:
                if '#if' in lines[j] and '#endif' not in lines[j]:
                    brace_count += 1
                elif '#endif' in lines[j]:
                    brace_count -= 1
                if 'VS_FIXEDFILEINFO' in lines[j]:
                    block_has_vs_fixed = True
                j += 1
            
            if block_has_vs_fixed and brace_count == 0:
                # This is the block we want to modify
                # Modify the first line
                new_lines.append('#if defined(_WIN32) && !defined(_GAMING_XBOX) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)')
                # Copy the rest of the block
                for k in range(block_start + 1, j):
                    new_lines.append(lines[k])
                i = j
                patched = True
                print("Patched dxil_validator.cpp for UWP")
                continue
        
        new_lines.append(line)
        i += 1
    
    if patched:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write('\n'.join(new_lines))
    else:
        # Fallback: try simple string replacement on the exact first line
        old_line = '#if defined(_WIN32) && !defined(_GAMING_XBOX)'
        new_line = '#if defined(_WIN32) && !defined(_GAMING_XBOX) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)'
        if old_line in content:
            # Only replace the first occurrence in the VS_FIXEDFILEINFO context
            idx = content.find('VS_FIXEDFILEINFO')
            if idx > 0:
                # Search backwards for the #if
                search_start = max(0, idx - 500)
                search_area = content[search_start:idx]
                if old_line in search_area:
                    # Replace in the search area
                    content = content[:search_start] + search_area.replace(old_line, new_line, 1) + content[idx:]
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(content)
                    print("Patched dxil_validator.cpp for UWP (fallback)")
                    patched = True
        
        if not patched:
            print("Could not find block to patch")
            exit(1)
else:
    print("dxil_validator.cpp already patched or VS_FIXEDFILEINFO not found")

print("Done patching dxil_validator.cpp")
