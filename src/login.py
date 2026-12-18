"""CQUPT-Login 3.0 · 电脑测试用，--self-test 不访问网络。"""
import argparse
import base64
import ipaddress
import json
import logging
import re
import socket
import time
from functools import reduce
from operator import xor
from typing import NamedTuple

import requests

# ==================== 配置区 ====================
USERNAME = ""  # 只填账号
PASSWORD = ""
# 运营商选择：移动填 cmcc，电信填 telecom，联通填 unicom
OPERATOR = "telecom"
# 认证设备：电脑端填 pc，手机端填 mobile，自动匹配账号前缀、终端参数和 UA
DEVICE = "pc"
PC_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/153.0.0.0 Safari/537.36 Edg/153.0.0.0"
MOBILE_UA = "Mozilla/5.0 (Linux; Android 9; zh-cn; MI 6 Build/PKQ1.190118.001) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/115.0.5790.168 Mobile Safari/537.36 XiaoMi/MiuiBrowser/17.5.40216"
# 认证页面更新后，请核对这两个标识。
PROGRAM_INDEX = "Tvt7Vv1796660704"
PAGE_INDEX = "KnmIJs1796660758"
KEEP_ALIVE_INTERVAL = 60
RETRY_INTERVAL = 5
# ================================================

HOST = "192.168.200.2"
AUTH_URL = f"http://{HOST}:803/eportal/portal/login"
TEST_URL = "http://www.msftconnecttest.com/connecttest.txt"
logger = logging.getLogger(__name__)


class DeviceProfile(NamedTuple):
    label: str
    prefix: str
    terminal_type: str
    mac_type: str
    ua: str


def device_profile(device):
    if device == "pc":
        return DeviceProfile("电脑端", "0", "1", "0", PC_UA)
    if device == "mobile":
        return DeviceProfile("手机端", "1", "2", "1", MOBILE_UA)
    raise ValueError("DEVICE 只能填写 pc 或 mobile")


def get_local_ip():
    """从到认证服务器的路由选择本机 IPv4。"""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect((HOST, 803))
        address = ipaddress.IPv4Address(sock.getsockname()[0])
    if address.is_loopback or address.is_unspecified:
        raise OSError("无有效校园网出口")
    return str(address)


def build_params(ip, username, password, operator, profile, v):
    """保留字段顺序、空字段以及两处 lang。"""
    key = reduce(xor, ip.encode("ascii"), 0)

    def encode(value):
        return bytes(byte ^ key for byte in value.encode("utf-8")).hex()

    def b64(value):
        return base64.b64encode(value.encode("utf-8")).decode("ascii")

    fields = [
        ("callback", "dr1003"), ("login_method", "1"), ("is_base64encode", "1"),
        ("user_account", b64(f",{profile.prefix},{username}@{operator}")),
        ("user_password", b64(password)), ("wlan_user_ip", ip),
        ("wlan_user_ipv6", ""), ("wlan_user_mac", "000000000000"),
        ("wlan_vlan_id", "0"), ("wlan_ac_ip", ""), ("wlan_ac_name", ""),
        ("authex_enable", ""), ("jsVersion", "4.5.2"), ("uuid", ""),
        ("terminal_type", profile.terminal_type), ("lang", "zh-cn"), ("user_agent", profile.ua),
        ("enable_r3", "0"), ("mac_type", profile.mac_type), ("rcn", ""),
        ("operate", "portal_login"), ("business_type", "1"),
        ("program_index", PROGRAM_INDEX), ("page_index", PAGE_INDEX),
    ]
    params = [(name, encode(value)) for name, value in fields]
    return params + [("encrypt", "1"), ("v", str(v)), ("lang", "zh")]


def portal_success(body):
    match = re.fullmatch(r"\s*dr1003\(\s*(\{.*\})\s*\)\s*;?\s*", body, re.S)
    if not match:
        return False
    try:
        data = json.loads(match[1])
    except ValueError:
        return False
    return str(data.get("result")) == "1"


def online(session):
    try:
        response = session.get(TEST_URL, timeout=5, allow_redirects=False)
        return response.status_code == 200 and response.content.rstrip(b"\r\n") == b"Microsoft Connect Test"
    except requests.RequestException:
        return False


def authenticate(session, profile):
    try:
        ip = get_local_ip()
        v = int(time.time() * 1000) % 10000
        params = build_params(ip, USERNAME, PASSWORD, OPERATOR, profile, v)
        headers = {"User-Agent": profile.ua, "Referer": f"http://{HOST}/"}
        logger.info("正在发起%s认证", profile.label)
        response = session.get(AUTH_URL, params=params, headers=headers,
                               timeout=10, allow_redirects=False)
    except (OSError, ValueError, requests.RequestException) as exc:
        # 网络异常原文可能包含带有认证信息的完整 URL。
        logger.error("请检查校园网路由和认证服务器连接（%s）", type(exc).__name__)
        return False
    if response.status_code != 200:
        logger.error("认证接口返回 HTTP %d", response.status_code)
        return False
    if portal_success(response.text):
        logger.info("Portal 认证成功（result=1）")
        return True
    if response.text.lstrip().startswith("<"):
        logger.error("认证接口返回 HTML，请检查认证页面及地址")
    else:
        logger.warning("未收到成功回调，请检查账号、密码、运营商及页面配置")
    return False


def self_test():
    samples = (
        ("pc", "545c596b425f4e6c7a285a28424f6074412a216c", "29", "28"),
        ("mobile", "545c5d6b425f4e6c7a285a28424f6074412a216c", "2a", "29"),
    )
    for device, account, terminal, mac in samples:
        profile = device_profile(device)
        params = build_params("10.0.100.107", "demo", "abc", "telecom", profile, 1234)
        fields = dict(params)
        if not (
            len(params) == 27 and fields["callback"] == "7c6a2928282b"
            and fields["user_account"] == account and fields["user_password"] == "414f5272"
            and fields["terminal_type"] == terminal and fields["mac_type"] == mac
        ):
            return False
    return (
        portal_success('dr1003({"result":1})')
        and portal_success('dr1003({"result":"1"})')
        and not portal_success('dr1003({"result":10})')
        and not portal_success("<html>error</html>")
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--self-test", action="store_true", help="仅用虚拟数据自检")
    mode.add_argument("--login", action="store_true", help="只提交一次认证并检查外网")
    args = parser.parse_args()
    try:
        profile = device_profile(DEVICE)
    except ValueError as exc:
        parser.error(str(exc))
    if args.self_test:
        passed = self_test()
        print("离线自检通过，未发出网络请求。" if passed else "离线自检失败。")
        return int(not passed)
    if not USERNAME or not PASSWORD or any(c in USERNAME for c in ",@"):
        parser.error("请填写账号和密码，账号不含前缀和运营商后缀")
    if OPERATOR not in ("cmcc", "telecom", "unicom"):
        parser.error("运营商请填写 cmcc、telecom 或 unicom")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    with requests.Session() as session:
        session.trust_env = False
        if args.login:
            success = authenticate(session, profile)
            time.sleep(2)
            reachable = online(session)
            logger.info("外网检测通过" if reachable else "外网检测未通过")
            return int(not success)
        logger.info("%s外网检测已启动，按 Ctrl+C 退出", profile.label)
        while True:
            if online(session):
                time.sleep(KEEP_ALIVE_INTERVAL)
                continue
            logger.warning("外网检测未通过，尝试认证")
            success = authenticate(session, profile)
            time.sleep(KEEP_ALIVE_INTERVAL if success else RETRY_INTERVAL)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("已停止。")
