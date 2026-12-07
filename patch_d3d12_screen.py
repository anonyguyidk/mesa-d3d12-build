import re

file_path = "src/gallium/drivers/d3d12/d3d12_screen.cpp"
with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

uwp_guard = '(!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)'

# 1. Replace all #ifndef _GAMING_XBOX with UWP-aware version
content = content.replace(
    '#ifndef _GAMING_XBOX',
    f'#if !defined(_GAMING_XBOX) && {uwp_guard}'
)

# 2. Replace #if ... !defined(_GAMING_XBOX) ... patterns
content = content.replace(
    '#if defined(_WIN32) && !defined(_GAMING_XBOX) && defined(HAVE_GALLIUM_D3D12_GRAPHICS)',
    f'#if defined(_WIN32) && !defined(_GAMING_XBOX) && defined(HAVE_GALLIUM_D3D12_GRAPHICS) && {uwp_guard}'
)
content = content.replace(
    '#if defined(_WIN32) && defined(_WIN64) && !defined(_GAMING_XBOX)',
    f'#if defined(_WIN32) && defined(_WIN64) && !defined(_GAMING_XBOX) && {uwp_guard}'
)

# 3. Fix #endif comments
content = content.replace('#endif /* _GAMING_XBOX */', '#endif /* !_GAMING_XBOX && !UWP */')
content = content.replace('#endif /* !_GAMING_XBOX */', '#endif /* !_GAMING_XBOX && !UWP */')

# 4. Fix the create_device section: 
# #ifdef _GAMING_XBOX ... #else ... #endif
# For UWP, we want the #else (desktop) path but without factory
# Change #ifdef _GAMING_XBOX to also exclude UWP from the Xbox 2-arg version
# Actually: for UWP, use the 3-arg desktop version but with nullptr factory
# Simplest: make UWP use the desktop path entirely
content = content.replace(
    '#ifdef _GAMING_XBOX\n\nstatic ID3D12Device3 *\ncreate_device(util_dl_library *d3d12_mod, IUnknown *adapter)',
    '#if defined(_GAMING_XBOX) && ' + uwp_guard + '\n\nstatic ID3D12Device3 *\ncreate_device(util_dl_library *d3d12_mod, IUnknown *adapter)'
)

# 5. Fix the call site in d3d12_init_screen
# Change: when UWP, use 3-arg create_device with nullptr factory
old_call = '''#if !defined(_GAMING_XBOX) && (!defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP)
      ID3D12DeviceFactory *factory = try_create_device_factory(screen->d3d12_mod);'''
new_call = '''#if defined(_GAMING_XBOX)
      screen->dev = create_device(screen->d3d12_mod, adapter);
#elif !defined(WINAPI_FAMILY) || WINAPI_FAMILY != WINAPI_FAMILY_APP
      ID3D12DeviceFactory *factory = try_create_device_factory(screen->d3d12_mod);'''
if old_call in content:
    content = content.replace(old_call, new_call)
    # Remove the #else Xbox path
    content = content.replace(
        '''#else
      screen->dev = create_device(screen->d3d12_mod, adapter);
#endif''',
        '''#else
      /* UWP: use desktop create_device with null factory */
      screen->dev = create_device(screen->d3d12_mod, adapter, nullptr);
#endif'''
    )

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)
print("Patched d3d12_screen.cpp for UWP")
