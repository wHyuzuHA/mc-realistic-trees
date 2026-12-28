"""Offline fragment contract. Browser tests require Playwright and local Chromium."""
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from make_native import SCHEMA, fragment
from validate_config import check


def fixture():
    c = json.loads((ROOT / 'configurator/example-draft.json').read_text(encoding='utf8'))
    c.update(goal='合成 </script><script>window.injected=true</script> __ROOT__',
             reference_files=['树冠.png', '枝架.jpg'], architecture='custom',
             geometry='foliage', region='测试地区', cultivation='garden', maturity='mature',
             view='east', bias=-.1, taper=0, voids=.3, tiers=5, twist=45, lift=1,
             reach=.65, bend=.4, pads=4, thickness=2, fronds=8, neck=.55, peak=.4,
             drop=.75, locks=['detail', 'skeleton'], diameter_m=.45,
             bark_tone='warm_brown', foliage_tone='fresh_green', seed=0)
    assert c.keys() == SCHEMA['properties'].keys()
    return c


class Native(unittest.TestCase):
    def test_structure(self):
        c = fixture()
        html = fragment(c, 'test-tree')
        self.assertNotRegex(html.lower(), r'<!doctype|<(?:html|body|head|iframe)\b')
        self.assertEqual(html.count('</script>'), 1)
        self.assertIn('document.getElementById(\'tree-test-tree\')', html)
        self.assertNotIn('document.currentScript', html)
        self.assertNotIn('window.openai=', html)
        self.assertNotIn('postMessage(', html)
        self.assertNotIn('fetch(', html)
        self.assertNotIn('__DATA__', html)
        self.assertNotIn('window.injected=true</script>', html)
        for bad in ('测试', 'a b', 'ABC', '../other'):
            self.assertRaises(ValueError, fragment, c, bad)
        for kwargs in (dict(status='confirmed'), dict(scale=0), dict(outputs=[])):
            self.assertRaises(ValueError, fragment, dict(c, **kwargs), 'tree')

    def test_browser(self):
        exe = os.environ.get('TREE_CHROMIUM') or shutil.which('chromium')
        if not exe or subprocess.run([exe,'--version'], capture_output=True, timeout=10).returncode:
            self.skipTest('Set TREE_CHROMIUM to a working local Chromium executable')
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('Playwright unavailable')
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=exe)
            page = browser.new_page()
            page.set_default_timeout(5000)
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.set_content('<iframe sandbox="allow-scripts" width="345" height="700"></iframe>')
            frame = page.frames[1]
            c = fixture()
            frame.set_content(fragment(c, 'tree-test'))
            self.assertFalse(errors, errors)
            self.assertFalse(frame.evaluate('Boolean(window.injected)'))
            self.assertTrue(frame.evaluate('document.documentElement.scrollWidth<=innerWidth'))
            fields = set(frame.locator('[data-field]').evaluate_all('els=>els.map(e=>e.dataset.field)'))
            expected = set(c) - {'schema','status','size_m'} | set(c['size_m'])
            self.assertEqual(fields, expected)
            button = frame.locator('[data-send]')
            status = frame.locator('[role=status]')
            button.click()
            self.assertIn('无法回传',status.inner_text())
            frame.evaluate("""() => {
              window.calls=[];
              window.openai={sendFollowUpMessage(payload){
                if(Object.keys(payload).sort().join(',') !== 'prompt,title') throw Error('unsupported host payload');
                calls.push([navigator.userActivation.isActive,payload]);
                return Promise.resolve();
              }};
            }""")
            button.evaluate('el=>el.click()')
            self.assertEqual(frame.evaluate('calls.length'),0)
            button.click()
            def sent():
                active,payload=frame.evaluate('calls.at(-1)')
                self.assertTrue(active)
                self.assertEqual(payload['title'],'确认配置并开始建模')
                self.assertEqual(set(payload), {'prompt','title'})
                title,data=payload['prompt'].split(' ',1)
                self.assertEqual(title,payload['title'])
                result=json.loads(data)
                self.assertEqual(check(result),[])
                return result
            self.assertEqual(sent(),dict(c,status='confirmed'))
            self.assertIn('等待',status.inner_text())
            frame.fill('[name=species]','')
            button.click()
            self.assertEqual(frame.evaluate('calls.length'),1)
            frame.fill('[name=species]','合成小样')
            frame.fill('[name=width]','10')
            frame.press('[name=scale]','End')
            self.assertIn('15 × 25 × 25',frame.inner_text('[data-size]'))
            frame.uncheck('[name=frozen_states]')
            frame.select_option('[name=geometry]','mixed')
            frame.click('summary')
            frame.fill('[name=tiers]','8')
            frame.uncheck('[value=detail]')
            frame.uncheck('[value=preview]')
            frame.fill('[name=reference_files]','叶片.jpg')
            self.assertIn('尚未确认',status.inner_text())
            self.assertEqual(frame.evaluate('calls.length'),1)
            button.click()
            self.assertEqual(sent(),dict(c,status='confirmed',species='合成小样',scale=1.5,
                size_m=dict(c['size_m'],width=10),frozen_states=False,geometry='mixed',
                tiers=8,locks=['skeleton'],outputs=['schem','axiom_txt'],reference_files=['叶片.jpg']))
            frame.evaluate("() => {window.openai.sendFollowUpMessage=()=>Promise.reject(Error('cancel'))}")
            button.click()
            self.assertIn('未能回传',status.inner_text())
            self.assertTrue(button.is_enabled())
            self.assertFalse(errors, errors)
            browser.close()


if __name__ == '__main__':
    unittest.main()
