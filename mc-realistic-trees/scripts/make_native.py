"""Optional Visualize fragment builder. No network, submission or modeling."""
import argparse
import json
import re
from pathlib import Path
from validate_config import SCHEMA, check

C = Path(__file__).resolve().parents[1] / 'configurator'


def fragment(draft, name):
    if not re.fullmatch(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*', name):
        raise ValueError('Use a new lowercase ASCII name, e.g. tree-config')
    errors = check(draft)
    if errors or draft['status'] != 'draft':
        raise ValueError(', '.join(errors) or 'Expected a draft')
    data = json.dumps([SCHEMA, draft], ensure_ascii=False, separators=(',', ':'))
    tokens = {'ROOT': 'tree-' + name, 'DATA': data.replace('<', r'\u003c')
              .replace(chr(8232), r'\u2028').replace(chr(8233), r'\u2029'),
              'CORE': (C / 'core.js').read_text(encoding='utf8')}
    template = (C / 'native.fragment.html').read_text(encoding='utf8')
    return re.sub(r'__(ROOT|DATA|CORE)__', lambda m: tokens[m[1]], template)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--draft', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    dest = args.output.resolve()
    if dest.suffix != '.html':
        parser.error('Expected a new .html path in the active visualization workspace')
    html = fragment(json.loads(args.draft.read_text(encoding='utf8')), dest.stem)
    with dest.open('x', encoding='utf8') as f:
        f.write(html)
    if dest.read_text(encoding='utf8') != html:
        raise OSError('Fragment read-back failed')
    print(json.dumps({'path': str(dest)}, ensure_ascii=False))
