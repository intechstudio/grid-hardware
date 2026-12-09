import os
import sys

import cadquery as cq

script_path = os.path.abspath(sys.argv[1])
out_dir = sys.argv[2] if len(sys.argv) > 2 else "temp"

os.makedirs(out_dir, exist_ok=True)

# Match plain `python script.py` import semantics, so a script can import
# sibling modules (e.g. a shared base plate) the same way it would in cq-editor.
sys.path.insert(0, os.path.dirname(script_path))

exported = []


def show_object(obj, name=None, options=None):
    exported.append((name or f"object{len(exported)}", obj))


namespace = {"show_object": show_object, "__name__": "__cq_export__", "__file__": script_path}

with open(script_path) as f:
    code = f.read()

exec(compile(code, script_path, "exec"), namespace)

if not exported:
    print(f"No show_object() calls found in {script_path}; nothing exported.")
    sys.exit(1)

for name, obj in exported:
    step_path = os.path.join(out_dir, f"{name}.step")
    stl_path = os.path.join(out_dir, f"{name}.stl")
    cq.exporters.export(obj, step_path)
    cq.exporters.export(obj, stl_path)
    print(f"Exported {name} -> {step_path}, {stl_path}")
