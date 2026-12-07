import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(os.environ['MF_MPFB_SOURCE'])/'src'))
import bpy
bpy.ops.preferences.addon_enable(module='mpfb')
exec(compile(Path(os.environ['MF_GENERATOR']).read_text(),os.environ['MF_GENERATOR'],'exec'))
