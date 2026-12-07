import re
file_path = "src/gallium/drivers/d3d12/d3d12_screen.cpp"
with open(file_path, "r", encoding="utf-8") as f:
    lines = f.readlines()

# Patch 1: Find and wrap the WindowFromDC block
for i, line in enumerate(lines):
    if "defined(_WIN32) && !defined(_GAMING_XBOX) && defined(HAVE_GALLIUM_D3D12_GRAPHICS)" in line:
        block_end = -1
        for j in range(i, min(len(lines), i + 30)):
            if "WindowFromDC" in lines[j]:
                brace_count = 0
                found_open = False
                for k in range(j, min(len(lines), j + 20)):
                    for ch in lines[k]:
                        if ch == "{":
                            brace_count += 1
                            found_open = True
                        elif ch == "}":
                            brace_count -= 1
                            if found_open and brace_count == 0:
                                block_end = k
                                break
                    if block_end != -1:
                        break
                if block_end != -1:
                    lines.insert(block_end + 1, "#endif /* UWP_INCOMPATIBLE */\n")
                    lines[i] = lines[i].rstrip() + " && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)\n"
                    print(f"Patched WindowFromDC block at line {i+1}-{block_end+1}")
                break

# Patch 2: Find and wrap SHGetKnownFolderPath usage
for i, line in enumerate(lines):
    if "SHGetKnownFolderPath" in line and not line.strip().startswith("//"):
        block_start = i
        for j in range(i, max(-1, i - 10), -1):
            if "d3d12_debug & D3D12_DEBUG_PIX" in lines[j]:
                block_start = j
                break
        
        block_end = -1
        brace_count = 0
        found_open = False
        for j in range(block_start, min(len(lines), block_start + 30)):
            for ch in lines[j]:
                if ch == "{":
                    brace_count += 1
                    found_open = True
                elif ch == "}":
                    brace_count -= 1
                    if found_open and brace_count == 0:
                        block_end = j
                        break
            if block_end != -1:
                break
        
        if block_end != -1:
            lines.insert(block_end + 1, "#endif /* UWP_INCOMPATIBLE */\n")
            lines.insert(block_start, "#if !defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP\n")
            print(f"Patched SHGetKnownFolderPath block at line {block_start+1}-{block_end+1}")
        break

with open(file_path, "w", encoding="utf-8") as f:
    f.writelines(lines)
print("Patched d3d12_screen.cpp for UWP")
