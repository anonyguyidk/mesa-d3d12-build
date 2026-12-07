import re

# Patch d3d12_screen.cpp to initialize disk cache
file_path = "src/gallium/drivers/d3d12/d3d12_screen.cpp"

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# Add disk cache include
if '#include "util/disk_cache.h"' not in content:
    content = content.replace(
        '#include "d3d12_screen.h"',
        '#include "d3d12_screen.h"\n#include "util/disk_cache.h"'
    )

# Add disk_cache member to d3d12_screen struct if not present
if 'struct disk_cache *disk_cache;' not in content:
    # Find the d3d12_screen struct and add disk_cache member
    old_struct = 'struct d3d12_screen {'
    new_struct = '''struct d3d12_screen {
   struct disk_cache *disk_cache;'''
    content = content.replace(old_struct, new_struct, 1)

# Add disk cache initialization in d3d12_create_screen
# Look for where other initialization happens
if 'disk_cache_create(' not in content:
    # Add after screen creation
    old_create = 'screen->base.destroy = d3d12_destroy_screen;'
    new_create = '''screen->base.destroy = d3d12_destroy_screen;
   screen->disk_cache = disk_cache_create("d3d12-shaders", NULL, 0);'''
    content = content.replace(old_create, new_create)

# Add disk cache destruction in d3d12_destroy_screen
if 'disk_cache_destroy(' not in content:
    old_destroy = 'void\nd3d12_destroy_screen(struct pipe_screen *pscreen)'
    new_destroy = '''void
d3d12_destroy_screen(struct pipe_screen *pscreen)
{
   struct d3d12_screen *screen = d3d12_screen(pscreen);
   if (screen->disk_cache)
      disk_cache_destroy(screen->disk_cache);'''
    content = content.replace(old_destroy, new_destroy)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)

print("Added disk cache init/destroy to d3d12_screen.cpp")
