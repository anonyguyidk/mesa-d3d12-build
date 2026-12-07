import re

file_path = "src/gallium/drivers/d3d12/d3d12_screen.cpp"
with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# Patch 1: Wrap WindowFromDC block with UWP check
# Find the specific #if condition and add UWP exclusion
old_pattern1 = r'#if defined\(_WIN32\) && !defined\(_GAMING_XBOX\) && defined\(HAVE_GALLIUM_D3D12_GRAPHICS\)'
new_pattern1 = '#if defined(_WIN32) && !defined(_GAMING_XBOX) && defined(HAVE_GALLIUM_D3D12_GRAPHICS) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)'
content = re.sub(old_pattern1, new_pattern1, content)

# Patch 2: Wrap SHGetKnownFolderPath block with UWP check
# Find the debug block with SHGetKnownFolderPath
old_pattern2 = r'(if \(d3d12_debug & D3D12_DEBUG_PIX\)\s*\{[^}]*SHGetKnownFolderPath[^}]*\})'
new_pattern2 = r'#if !defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP\n\1\n#endif /* UWP_INCOMPATIBLE */'
content = re.sub(old_pattern2, new_pattern2, content, flags=re.DOTALL)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)
print("Patched d3d12_screen.cpp for UWP")
