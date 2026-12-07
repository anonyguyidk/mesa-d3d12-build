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

# Pattern 1: Guard the get_dll_version function definition
# Change: #ifndef _GAMING_XBOX -> #if !defined(_GAMING_XBOX) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)
# This occurs before the static uint64_t get_dll_version function
old_func_guard = "#ifndef _GAMING_XBOX"
new_func_guard = "#if !defined(_GAMING_XBOX) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)"

# Find the occurrence that precedes get_dll_version
idx_func = content.find("static uint64_t\nget_dll_version")
if idx_func != -1:
    # Search backwards for the #ifndef _GAMING_XBOX
    search_before = content[:idx_func]
    idx_guard = search_before.rfind(old_func_guard)
    if idx_guard != -1:
        content = content[:idx_guard] + content[idx_guard:].replace(old_func_guard, new_func_guard, 1)
        print("Patched get_dll_version function guard")
    else:
        print(f"Could not find function guard before get_dll_version")
else:
    print("get_dll_version function not found")

# Pattern 2: Guard the call site in get_filtered_validator_version
# Change: #ifndef _GAMING_XBOX -> #if !defined(_GAMING_XBOX) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)
# This occurs in the switch case for DXIL_VALIDATOR_1_6
idx_call = content.find("get_dll_version(mod)")
if idx_call != -1:
    # Search backwards for the #ifndef _GAMING_XBOX
    search_before = content[:idx_call]
    idx_guard2 = search_before.rfind(old_func_guard)
    if idx_guard2 != -1:
        content = content[:idx_guard2] + content[idx_guard2:].replace(old_func_guard, new_func_guard, 1)
        print("Patched get_dll_version call site guard")
    else:
        print(f"Could not find call site guard before get_dll_version call")
else:
    print("get_dll_version call not found")

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)

print("Done patching dxil_validator.cpp")
