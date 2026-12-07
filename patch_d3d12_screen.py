import re

file_path = "src/gallium/drivers/d3d12/d3d12_screen.cpp"
with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# Replace all !defined(_GAMING_XBOX) / #ifndef _GAMING_XBOX with UWP-aware guards
# Pattern: #ifndef _GAMING_XBOX -> #if !defined(_GAMING_XBOX) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)
content = content.replace(
    '#ifndef _GAMING_XBOX',
    '#if !defined(_GAMING_XBOX) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)'
)

# Pattern: !defined(_GAMING_XBOX) in #if lines -> add UWP check
content = content.replace(
    '#if defined(_WIN32) && !defined(_GAMING_XBOX) && defined(HAVE_GALLIUM_D3D12_GRAPHICS)',
    '#if defined(_WIN32) && !defined(_GAMING_XBOX) && defined(HAVE_GALLIUM_D3D12_GRAPHICS) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)'
)
content = content.replace(
    '#if defined(_WIN32) && defined(_WIN64) && !defined(_GAMING_XBOX)',
    '#if defined(_WIN32) && defined(_WIN64) && !defined(_GAMING_XBOX) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)'
)

# Fix #endif comments that reference _GAMING_XBOX to match
content = content.replace(
    '#endif /* _GAMING_XBOX */',
    '#endif /* !_GAMING_XBOX && !UWP */'
)
content = content.replace(
    '#endif /* !_GAMING_XBOX */',
    '#endif /* !_GAMING_XBOX && !UWP */'
)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)
print("Patched d3d12_screen.cpp for UWP - all _GAMING_XBOX guards now exclude UWP")
