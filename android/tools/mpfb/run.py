"""Install the pinned source as a local Blender extension, not a legacy addon."""
import os, shutil, importlib
from pathlib import Path
import bpy
import addon_utils
source = Path(os.environ['MF_MPFB_SOURCE']) / 'src' / 'mpfb'
repos = bpy.context.preferences.extensions.repos
repo = next((r for r in repos if r.module == 'user_default'), None)
if repo is None:
    raise RuntimeError('Default local extension repository missing')
repo.enabled = True
destination = Path(repo.directory) / 'mpfb'
destination.parent.mkdir(parents=True, exist_ok=True)
if destination.exists():
    raise RuntimeError('Expected clean CI extension directory: '+str(destination))
shutil.copytree(source, destination)
addon_utils.modules_refresh()
module = 'bl_ext.' + repo.module + '.mpfb'
result = bpy.ops.preferences.addon_enable(module=module)
if 'FINISHED' not in result or module not in bpy.context.preferences.addons:
    raise RuntimeError('Failed to enable '+module)
mpfb = importlib.import_module(module)
if not mpfb.MPFB_CONTEXTUAL_INFORMATION or not mpfb.MPFB_CONTEXTUAL_INFORMATION.get('SERVICES'):
    raise RuntimeError('MPFB service registration incomplete')
print('MPFB extension initialized:', module, mpfb.VERSION, flush=True)
os.environ['MF_MPFB_MODULE'] = module
generator = Path(os.environ['MF_GENERATOR'])
exec(compile(generator.read_text(), str(generator), 'exec'))
