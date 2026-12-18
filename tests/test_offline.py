"""离线检查，不访问任何网络。"""
import base64
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests

ROOT = Path(__file__).resolve().parents[1]


spec = importlib.util.spec_from_file_location("login", ROOT / "src" / "login.py")
login = importlib.util.module_from_spec(spec)
spec.loader.exec_module(login)


class OfflineTest(unittest.TestCase):
    def test_device_config(self):
        self.assertTrue(login.self_test())
        for invalid in ("", "other", "PC", " mobile"):
            with self.assertRaisesRegex(ValueError, "DEVICE"):
                login.device_profile(invalid)

    def test_params(self):
        for device, prefix, terminal in (("pc", "0", "1"), ("mobile", "1", "2")):
            profile = login.device_profile(device)
            expected_ua = login.PC_UA if device == "pc" else login.MOBILE_UA
            for operator in ("cmcc", "telecom", "unicom"):
                with self.subTest(device=device, operator=operator):
                    password = "a+?/$#& 中文"
                    pairs = login.build_params("10.0.100.107", "00123", password, operator, profile, 42)
                    self.assertEqual(len(pairs), 27)
                    self.assertEqual(pairs[-3:], [("encrypt", "1"), ("v", "42"), ("lang", "zh")])
                    self.assertEqual([v for k, v in pairs if k == "lang"], ["6270357b76", "zh"])
                    values = {k: bytes(c ^ 24 for c in bytes.fromhex(v)) for k, v in pairs[:-3]}
                    account = base64.b64decode(values["user_account"]).decode()
                    self.assertEqual(account, f",{prefix},00123@{operator}")
                    self.assertEqual(base64.b64decode(values["user_password"]).decode(), password)
                    self.assertEqual(values["mac_type"].decode(), prefix)
                    self.assertEqual(values["terminal_type"].decode(), terminal)
                    self.assertEqual(values["user_agent"], expected_ua.encode())
                    self.assertEqual(values["jsVersion"], b"4.5.2")
                    self.assertEqual(values["wlan_user_ip"], b"10.0.100.107")
                    self.assertEqual(values["wlan_user_mac"], b"000000000000")
                    self.assertEqual(values["wlan_user_ipv6"], b"")

    def test_responses(self):
        for bad in ("", "<html>", "dr1003({})", 'dr1003({"result":0,"msg":"不成功"})',
                    'dr1003({"result":10})', 'dr1003({"result":true})', 'other({"result":1})'):
            self.assertFalse(login.portal_success(bad))
        self.assertTrue(login.portal_success(' dr1003({"result":1,"msg":"OK"}); '))
        self.assertTrue(login.portal_success('dr1003({"result":"1"})'))

    @patch("logging.basicConfig")
    @patch("time.sleep")
    @patch.object(login, "get_local_ip", return_value="10.0.100.107")
    @patch("requests.Session")
    @patch("sys.argv", ["login.py", "--login"])
    @patch.multiple(login, USERNAME="demo", PASSWORD="abc")
    def test_device_switch(self, session, get_ip, sleep, setup_logs):
        client = session.return_value.__enter__.return_value
        client.get.return_value = Mock(status_code=200, text='dr1003({"result":1})',
                                       content=b"Microsoft Connect Test")
        for device, ua in (("pc", login.PC_UA), ("mobile", login.MOBILE_UA)):
            with self.subTest(device=device), patch.object(login, "DEVICE", device):
                client.reset_mock()
                with self.assertLogs("login"):
                    self.assertEqual(login.main(), 0)
                self.assertEqual(client.get.call_args_list[0].kwargs["headers"]["User-Agent"], ua)

    def test_network_is_mocked(self):
        for device in ("pc", "mobile"):
            profile = login.device_profile(device)
            session = Mock()
            session.get.return_value = Mock(status_code=200, content=b"<html>")
            self.assertFalse(login.online(session))
            session.get.return_value.content = b"Microsoft Connect Test"
            self.assertTrue(login.online(session))
            session.get.return_value.text = 'dr1003({"result":1})'
            with patch.object(login, "get_local_ip", return_value="10.0.100.107"):
                self.assertTrue(login.authenticate(session, profile))
                args, kwargs = session.get.call_args
                self.assertEqual(args[0], "http://192.168.200.2:803/eportal/portal/login")
                self.assertFalse(kwargs["allow_redirects"])
                ua = kwargs["headers"]["User-Agent"]
                self.assertEqual(ua, login.PC_UA if device == "pc" else login.MOBILE_UA)
                self.assertEqual(dict(kwargs["params"])["user_agent"],
                                 bytes(c ^ 24 for c in ua.encode()).hex())
                session.get.side_effect = requests.Timeout("sensitive-url")
                with self.assertLogs("login", level="ERROR") as logs:
                    self.assertFalse(login.authenticate(session, profile))
                self.assertNotIn("sensitive-url", str(logs.output))


if __name__ == "__main__":
    unittest.main()
