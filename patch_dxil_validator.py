file_path = "src/microsoft/compiler/dxil_validator.cpp"

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# Guard VS_FIXEDFILEINFO usage for UWP
# The version query block uses VS_FIXEDFILEINFO which is not available on UWP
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

content = content.replace(old_block, new_block)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)

print("Patched dxil_validator.cpp for UWP")
