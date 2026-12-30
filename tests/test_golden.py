import json
from pathlib import Path

import make_golden


def test_golden_file_is_up_to_date():
    saved = json.loads((Path(__file__).parent / "golden.json").read_text())
    assert json.loads(json.dumps(make_golden.build())) == saved
