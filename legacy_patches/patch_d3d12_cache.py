import re

# Patch d3d12_compiler.cpp to add disk cache support
file_path = "src/gallium/drivers/d3d12/d3d12_compiler.cpp"

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# Add disk cache includes at the top (use disk_cache.h which pulls in blake3)
cache_includes = '''#include "util/disk_cache.h"
#include "util/mesa-blake3.h"
'''

# Add after existing includes
if '#include "d3d12_compiler.h"' in content and 'util/disk_cache.h' not in content:
    content = content.replace(
        '#include "d3d12_compiler.h"',
        '#include "d3d12_compiler.h"\n' + cache_includes
    )

# Add cache helper functions before d3d12_compile_shader
cache_helpers = '''
static void
compute_shader_cache_key(struct d3d12_context *ctx,
                         const struct pipe_shader_state *shader,
                         enum pipe_shader_type stage,
                         cache_key key)
{
   struct disk_cache *cache = ctx->dev->disk_cache;
   if (!cache) {
      memset(key, 0, sizeof(cache_key));
      return;
   }

   /* Use disk_cache_compute_key which handles blake3 internally */
   blake3_hasher hasher;
   _mesa_blake3_init(&hasher);
   _mesa_blake3_update(&hasher, shader->tokens, shader->num_tokens * sizeof(uint32_t));

   /* Include variant state in key */
   if (stage == PIPE_SHADER_FRAGMENT) {
      struct d3d12_fs_variant_key fs_key = {};
      d3d12_init_fs_variant_key(ctx, &fs_key);
      _mesa_blake3_update(&hasher, &fs_key, sizeof(fs_key));
   } else if (stage == PIPE_SHADER_VERTEX) {
      struct d3d12_vs_variant_key vs_key = {};
      d3d12_init_vs_variant_key(ctx, &vs_key);
      _mesa_blake3_update(&hasher, &vs_key, sizeof(vs_key));
   }

   uint8_t hash[BLAKE3_OUT_LEN];
   _mesa_blake3_final(&hasher, hash, BLAKE3_OUT_LEN);
   memcpy(key, hash, sizeof(cache_key));
}

static struct dxil_shader *
d3d12_lookup_cached_shader(struct d3d12_context *ctx,
                           const struct pipe_shader_state *shader,
                           enum pipe_shader_type stage,
                           const cache_key key)
{
   struct disk_cache *cache = ctx->dev->disk_cache;
   if (!cache)
      return NULL;

   size_t size;
   void *data = disk_cache_get(cache, key, &size);
   if (!data)
      return NULL;

   struct dxil_shader *dxil = CALLOC_STRUCT(dxil_shader);
   if (!dxil) {
      free(data);
      return NULL;
   }

   dxil->bytecode = data;
   dxil->size = size;
   return dxil;
}

static void
d3d12_cache_shader(struct d3d12_context *ctx,
                   const cache_key key,
                   const struct dxil_shader *dxil)
{
   struct disk_cache *cache = ctx->dev->disk_cache;
   if (!cache || !dxil || !dxil->bytecode)
      return;

   disk_cache_put(cache, key, dxil->bytecode, dxil->size);
}

'''

# Insert before d3d12_compile_shader function
if 'd3d12_compile_shader(' in content and 'compute_shader_cache_key' not in content:
    content = content.replace(
        'd3d12_compile_shader(',
        cache_helpers + 'd3d12_compile_shader(',
        1
    )

# Modify d3d12_compile_shader to use cache
old_compile = '''struct dxil_shader *
d3d12_compile_shader(struct d3d12_context *ctx,
                     const struct pipe_shader_state *shader,
                     enum pipe_shader_type stage)
{'''

new_compile = '''struct dxil_shader *
d3d12_compile_shader(struct d3d12_context *ctx,
                     const struct pipe_shader_state *shader,
                     enum pipe_shader_type stage)
{
   cache_key cache_key;
   struct dxil_shader *cached;

   compute_shader_cache_key(ctx, shader, stage, cache_key);
   cached = d3d12_lookup_cached_shader(ctx, shader, stage, cache_key);
   if (cached)
      return cached;
'''

if old_compile in content:
    content = content.replace(old_compile, new_compile)

# Add cache put at end of compile function (before return)
lines = content.split('\n')
in_compile = False
return_idx = -1
for i, line in enumerate(lines):
    if 'd3d12_compile_shader(' in line and 'compute_shader_cache_key' not in lines[max(0,i-50):i]:
        in_compile = True
    if in_compile and 'return dxil;' in line:
        return_idx = i
        break

if return_idx > 0:
    lines.insert(return_idx, '   d3d12_cache_shader(ctx, cache_key, dxil);')
    content = '\n'.join(lines)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)

print("Added disk cache support to d3d12_compiler.cpp (blake3-based)")
