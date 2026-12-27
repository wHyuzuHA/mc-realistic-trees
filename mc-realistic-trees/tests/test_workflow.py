"""Offline form handoff only. Never calls a browser, network or tree builder."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Workflow(unittest.TestCase):
    def test_prefill_and_handoff(self):
        # This V2 fixture is shared byte-for-byte with v2.1.1.
        legacy = json.loads((ROOT/'configurator/example-draft.json').read_text(encoding='utf8'))
        cases = [
            legacy,
            dict(legacy, species='樱花', goal='春季樱花', scene='landscape', season='spring',
                 architecture='natural', diameter_m=0.42, bark_tone='warm_brown',
                 foliage_tone='fresh_green', geometry='mixed', frozen_states=False),
            dict(legacy, species='椰子树', goal='配置测试', architecture='palm', fronds=9),
            dict(legacy, species='柳树', goal='配置测试', architecture='weeping', drop=0.65),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            def run(tool, *args, expected=0):
                process = subprocess.run([sys.executable,'-ESB',ROOT/'scripts'/tool,*args],
                                         cwd=work,capture_output=True,text=True)
                self.assertEqual(process.returncode, expected, process.stderr)
            for c in cases:
                with self.subTest(species=c['species']):
                    draft, page, out = (work/n for n in ('draft.json','预填.html','confirmed.json'))
                    draft.write_text(json.dumps(c,ensure_ascii=False),encoding='utf8')
                    run('validate_config.py', draft)
                    run('validate_config.py', '--require-confirmed', draft, expected=2)
                    run('make_configurator.py', '--draft', draft, '--output', page)
                    out.unlink(missing_ok=True)
                    subprocess.run(['node',ROOT/'tests/test_config.js','--prefill',page,draft,out],
                                   cwd=work,check=True)
                    result=json.loads(out.read_text(encoding='utf8'))
                    run('validate_config.py', '--require-confirmed', out)
                    for k,v in c.items():
                        self.assertEqual(result[k], {'fronds':10,'status':'confirmed'}.get(k,v), k)
            self.assertEqual(set(work.iterdir()),{draft,page,out})
            draft.write_text(json.dumps(dict(legacy,scale=0)),encoding='utf8')
            run('make_configurator.py','--draft',draft,'--output','bad.html',expected=1)
            self.assertFalse((work/'bad.html').exists())


if __name__=='__main__':
    unittest.main()
