#!/bin/bash
# Python and libraries visible to sandboxed packages (no FIXI code, no model code)
set -euo pipefail; source "$(dirname "$0")/../scripts/env.sh"; cd $FIXI; export UV_LINK_MODE=copy
uv python install -q 3.12; ln -sfn "$(dirname "$(dirname "$(readlink -f "$(uv python find --managed-python 3.12)")")")" testpy
[ -d testsite/pytest ] || uv pip install -q --python testpy/bin/python3 --target testsite pytest hypothesis parameterized pytest-mock pytest-asyncio freezegun mock typing_extensions six attrs packaging more-itertools sortedcontainers click pyyaml python-dateutil tomli tomlkit pytz jinja2 markupsafe pygments colorama tabulate wrapt decorator requests pydantic numpy rich lark pyparsing multidict
uv pip freeze --path testsite > results/testsite.lock; testpy/bin/python3 -V; ls testsite | wc -l; echo TESTENV_OK
