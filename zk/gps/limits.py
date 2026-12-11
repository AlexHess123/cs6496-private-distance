"""Shared input policy; the reusable proof circuit still has 16 slots."""
import json
from pathlib import Path
_policy=json.loads(Path(__file__).with_name('limits.json').read_text())
CAPACITY=_policy['capacity']
MAX_INPUT_POINTS=_policy['maxInputPoints']
if CAPACITY!=16 or type(MAX_INPUT_POINTS) is not int or MAX_INPUT_POINTS<2:
 raise ValueError('Invalid GPS packet limits')
MAX_CHUNKS=(MAX_INPUT_POINTS-2)//(CAPACITY-1)+1
