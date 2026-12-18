"""离线检查，不访问任何网络。"""
import base64
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests

ROOT = Path(__file__).resolve().parents[1]


def load(device):
    spec = importlib.util.spec_from_file_location(device, ROOT / "src" / device / "login.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OfflineTest(unittest.TestCase):
    def test_params(self):
        for device, prefix, terminal in (("pc", "0", "1"), ("mobile", "1", "2")):
            login = load(device)
            self.assertTrue(login.self_test())
            for operator in ("cmcc", "telecom", "unicom"):
                with self.subTest(device=device, operator=operator):
                    password = "a+?/$#& 中文"
                    pairs = login.build_params("10.0.100.107", "00123", password, operator, "Test", 42)
                    self.assertEqual(len(pairs), 27)
                    self.assertEqual(pairs[-3:], [("encrypt", "1"), ("v", "42"), ("lang", "zh")])
                    self.assertEqual([v for k, v in pairs if k == "lang"], ["6270357b76", "zh"])
                    values = {k: bytes(c ^ 24 for c in bytes.fromhex(v)) for k, v in pairs[:-3]}
                    account = base64.b64decode(values["user_account"]).decode()
                    self.assertEqual(account, f",{prefix},00123@{operator}")
                    self.assertEqual(base64.b64decode(values["user_password"]).decode(), password)
                    self.assertEqual(values["mac_type"].decode(), prefix)
                    self.assertEqual(values["terminal_type"].decode(), terminal)
                    self.assertEqual(values["user_agent"], b"Test")
                    self.assertEqual(values["jsVersion"], b"4.5.2")
                    self.assertEqual(values["wlan_user_ip"], b"10.0.100.107")
                    self.assertEqual(values["wlan_user_mac"], b"000000000000")
                    self.assertEqual(values["wlan_user_ipv6"], b"")

    def test_responses(self):
        for device in ("pc", "mobile"):
            login = load(device)
            for bad in ("", "<html>", "dr1003({})", 'dr1003({"result":0,"msg":"不成功"})',
                        'dr1003({"result":10})', 'dr1003({"result":true})', 'other({"result":1})'):
                self.assertFalse(login.portal_success(bad))
            self.assertTrue(login.portal_success(' dr1003({"result":1,"msg":"OK"}); '))
            self.assertTrue(login.portal_success('dr1003({"result":"1"})'))

    def test_network_is_mocked(self):
        for device in ("pc", "mobile"):
            login = load(device)
            session = Mock()
            session.get.return_value = Mock(status_code=200, content=b"<html>")
            self.assertFalse(login.online(session))
            session.get.return_value.content = b"Microsoft Connect Test"
            self.assertTrue(login.online(session))
            session.get.return_value.text = 'dr1003({"result":1})'
            with patch.object(login, "get_local_ip", return_value="10.0.100.107"):
                self.assertTrue(login.authenticate(session))
                args, kwargs = session.get.call_args
                self.assertEqual(args[0], "http://192.168.200.2:803/eportal/portal/login")
                self.assertFalse(kwargs["allow_redirects"])
                ua = kwargs["headers"]["User-Agent"]
                self.assertEqual(dict(kwargs["params"])["user_agent"],
                                 bytes(c ^ 24 for c in ua.encode()).hex())
                session.get.side_effect = requests.Timeout("sensitive-url")
                with self.assertLogs(device, level="ERROR") as logs:
                    self.assertFalse(login.authenticate(session))
                self.assertNotIn("sensitive-url", str(logs.output))


if __name__ == "__main__":
    unittest.main()
