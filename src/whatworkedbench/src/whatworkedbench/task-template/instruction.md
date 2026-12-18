@PROMPT@

## Terminal interface

The public workflow is also available at /workspace/public.json. Use these commands from the terminal.

- `wwb status` shows your current measurements and remaining budget.
- `wwb observe_many MASK [MASK ...]` purchases a batch atomically.
- `wwb calculate_python script.py` runs a calculation in a fresh process with the current observations available as the variable `observations`. Use this command for numerical calculations.
- `wwb submit_diagnosis predictions.json` submits a JSON object mapping each binary mask string to a utility. Alternatively use `wwb submit_diagnosis ridge_main` or `wwb submit_diagnosis ridge_pair`.

Submit once. The measurements service retains your final submission.
