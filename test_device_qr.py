import re
import shutil
import subprocess
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from local_access import LocalAccess


INVITE = 'http://192.168.199.253:65535/pair#AbC0123_xYz-Ef5678UOpqr-90_wXyz'
STATIC = Path(__file__).resolve().parent / 'static'


class DeviceQRTests(unittest.TestCase):
    def test_svg_decodes_to_full_original_address(self):
        try:
            import cv2
            import numpy as np
        except ImportError:
            self.skipTest('Independent QR decoding requires OpenCV and NumPy')
        node = shutil.which('node')
        if not node:
            self.skipTest('JavaScript rendering requires Node.js')
        script = """
          const fs = require('node:fs');
          const vm = require('node:vm');
          const context = vm.createContext({ url: process.argv[1] });
          for (const path of ['vendor/qrcodegen-v1.8.0-es6.js', 'device-qr.js']) {
            vm.runInContext(fs.readFileSync(path, 'utf8'), context);
          }
          if (vm.runInContext('DeviceQR.render(null)', context) !== '') process.exit(1);
          process.stdout.write(vm.runInContext('DeviceQR.render(url)', context));
        """
        rendered = subprocess.run([node, '-e', script, INVITE], cwd=STATIC, check=True,
                                  capture_output=True, encoding='utf-8').stdout
        figure = ET.fromstring(rendered)
        svg, caption = figure
        self.assertIn('mesmo Wi-Fi', caption.text)
        self.assertEqual(svg.attrib['role'], 'img')
        background, path = svg
        self.assertEqual(background.attrib['fill'], '#fff')
        self.assertEqual(path.attrib['fill'], '#000')
        size = int(svg.attrib['viewBox'].split()[-1])
        scale = 8
        image = np.full((size * scale, size * scale), 255, dtype=np.uint8)
        for x, y in re.findall(r'M(\d+) (\d+)h1v1h-1z', path.attrib['d']):
            x, y = int(x), int(y)
            self.assertTrue(4 <= x < size - 4 and 4 <= y < size - 4)
            image[y * scale:(y + 1) * scale, x * scale:(x + 1) * scale] = 0
        decoded, _, _ = cv2.QRCodeDetector().detectAndDecode(image)
        self.assertEqual(decoded, INVITE)

    def test_invitation_is_host_only_and_disable_revokes_it(self):
        access = LocalAccess(65535)
        first = INVITE.split('#', 1)[1]
        second = '8XBYZzbmK5HH8sk1zK5vUGWY3UgZwshD'
        with (patch('local_access.lan_address', return_value='192.168.199.253'),
              patch('local_access.socket.socket'), patch('local_access.uvicorn.Server'),
              patch('local_access.uvicorn.Config'), patch('local_access.threading.Thread') as worker,
              patch('local_access.secrets.token_urlsafe', side_effect=[first, second])):
            worker.return_value.is_alive.return_value = False
            access.enable(object())
            self.assertEqual(access.state()['url'], INVITE)
            self.assertIsNone(access.state(local=False)['url'])
            self.assertTrue(access.valid_secret(first))
            access.disable()
            self.assertIsNone(access.state()['url'])
            self.assertFalse(access.valid_secret(first))
            access.enable(object())
            self.assertTrue(access.state()['url'].endswith('#' + second))
            self.assertFalse(access.valid_secret(first))
            self.assertTrue(access.valid_secret(second))
            self.assertIsNone(access.state(local=False)['url'])


if __name__ == '__main__':
    unittest.main()
