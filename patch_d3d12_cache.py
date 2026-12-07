import re

# Patch d3d12_compiler.cpp to add disk cache support
file_path = "src/gallium/drivers/d3d12/d3d12_compiler.cpp"

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# Add disk cache includes at the top
cache_includes = '''#include "util/disk_cache.h"
#include "util/mesa-sha1.h"
#include "nir_serialize.h"
'''

# Add after existing includes
if '#include "d3d12_compiler.h"' in content:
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
                         unsigned char *cache_key)
{
   struct mesa_sha1 sha1;
   unsigned char hash[20];

   _mesa_sha1_init(&sha1);
   _mesa_sha1_update(&sha1, shader->tokens, shader->num_tokens * sizeof(uint32_t));
   
   // Include variant state in key
   if (stage == PIPE_SHADER_FRAGMENT) {
      struct d3d12_fs_variant_key key = {};
      d3d12_init_fs_variant_key(ctx, &key);
      _mesa_sha1_update(&sha1, &key, sizeof(key));
   } else if (stage == PIPE_SHADER_VERTEX) {
      struct d3d12_vs_variant_key key = {};
      d3d12_init_vs_variant_key(ctx, &key);
      _mesa_sha1_update(&sha1, &key, sizeof(key));
   }

   _mesa_sha1_final(&sha1, hash);
   memcpy(cache_key, hash, 20);
}

static struct dxil_shader *
d3d12_lookup_cached_shader(struct d3d12_context *ctx,
                           const struct pipe_shader_state *shader,
                           enum pipe_shader_type stage,
                           const unsigned char *cache_key)
{
   struct disk_cache *cache = ctx->dev->disk_cache;
   if (!cache)
      return NULL;

   size_t size;
   void *data = disk_cache_get(cache, cache_key, &size);
   if (!data)
      return NULL;

   // Deserialize DXIL shader from cache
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
                   const unsigned char *cache_key,
                   const struct dxil_shader *dxil)
{
   struct disk_cache *cache = ctx->dev->disk_cache;
   if (!cache || !dxil || !dxil->bytecode)
      return;

   disk_cache_put(cache, cache_key, dxil->bytecode, dxil->size);
}

'''

# Insert before d3d12_compile_shader function
if 'd3d12_compile_shader(' in content:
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
   unsigned char cache_key[20];
   struct dxil_shader *cached;

   compute_shader_cache_key(ctx, shader, stage, cache_key);
   cached = d3d12_lookup_cached_shader(ctx, shader, stage, cache_key);
   if (cached)
      return cached;
'''

content = content.replace(old_compile, new_compile)

# Add cache put at end of compile function (before return)
# Find the return statement in d3d12_compile_shader
lines = content.split('\n')
in_compile = False
return_idx = -1
for i, line in enumerate(lines):
    if 'd3d12_compile_shader(' in line:
        in_compile = True
    if in_compile and 'return dxil;' in line:
        return_idx = i
        break

if return_idx > 0:
    lines.insert(return_idx, '   d3d12_cache_shader(ctx, cache_key, dxil);')
    content = '\n'.join(lines)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)

print("Added disk cache support to d3d12_compiler.cpp")
