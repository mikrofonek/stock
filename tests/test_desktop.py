import os
import socket
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import runtime


class Desktop(unittest.TestCase):
    def test_busy_port_uses_another_loopback_port(self):
        with socket.socket() as busy:
            busy.bind(('127.0.0.1', 0))
            busy.listen()
            port = busy.getsockname()[1]
            server = runtime.local_server(lambda env, start: [], port, fallback=True)
            try:
                self.assertEqual(server.socket.getsockname()[0], '127.0.0.1')
                self.assertNotEqual(int(server.effective_port), port)
                self.assertTrue(server.socket.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN))
            finally:
                server.task_dispatcher.shutdown()
                server.close()

    @unittest.skipUnless(os.name == 'nt', 'Zástupce Windows')
    def test_shortcut_reopens_same_browser_url(self):
        opened = threading.Event()
        url = 'http://127.0.0.1:12345/'
        with tempfile.TemporaryDirectory() as td, patch('os.startfile', side_effect=lambda u: opened.set()) as browser:
            with runtime.desktop_launcher(Path(td)) as launch:
                launch(url)
                browser.assert_called_once_with(url)
                opened.clear()
                with runtime.desktop_launcher(Path(td)) as second:
                    self.assertIsNone(second)
                self.assertTrue(opened.wait(3))
                self.assertEqual(browser.call_count, 2)
                browser.assert_called_with(url)
