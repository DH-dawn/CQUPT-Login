# User-Agent 参考与替换方法

[返回项目说明](../README.md)

本文列出 `User-Agent`（UA）示例和[替换步骤](#在脚本中如何替换)。建议先用自己浏览器登录时的 UA 在电脑上验证，再将同一值填入路由器的 Shell 脚本。

## v3.0 的请求头变化

| 对比项 | v2.0 | v3.0 |
| --- | --- | --- |
| 设备选择 | 由脚本所在目录决定 | 在同一份脚本中用 `DEVICE` 切换 |
| HTTP 请求头 | 携带 `User-Agent`，电脑端 Shell 的 wget 使用通用值 | Python、curl 和 wget 各自使用本脚本选中的 `PC_UA` 或 `MOBILE_UA` |
| 查询参数 | 没有 `user_agent` | 同一 UA 经编码后写入 `user_agent` |
| `Referer` | 电脑端指向 `:801/eportal/extern/11/ip/2/`。手机端 Python 使用首页，Shell 使用带 `:801` 的首页 | 两端均使用 `http://192.168.200.2/`，与登录接口的 `803` 端口分开 |

复制 UA 时，请从浏览器的 **请求标头** 中复制 `User-Agent` 的值。不要复制 URL 中的十六进制 `user_agent`，脚本会自动完成编码。[完整请求对照](../CHANGELOG.md#请求参数对照)列出了其他参数。

下方的浏览器字符串用于展示格式，未逐台验证校园网认证结果。小米 6、10 的条目为构造样例，小米 17、OPPO A5 使用通用 Android 格式，iPhone 样例来自 WebKit 公布的浏览器格式。

## 先了解 UA 中的设备信息

- 现代 Chromium 浏览器会精简 UA。Android 可能统一显示 `Android 10; K`，macOS 可能显示固定的 `Intel Mac OS X 10_15_7`，这些字段不一定是设备真实系统信息。[Chromium 官方说明](https://www.chromium.org/updates/ua-reduction/)
- Windows 10 和 Windows 11 的 Chrome / Edge 都可能包含 `Windows NT 10.0`，不能通过把它改成 `Windows NT 11.0` 来获得真实的 Windows 11 UA。[Microsoft 官方说明](https://learn.microsoft.com/en-us/microsoft-edge/web-platform/how-to-detect-win11)
- Safari 的常规 iPhone UA 不包含“iPhone 17”这样的具体机型；WebKit 公布的 Safari 26.0 示例仍包含 `iPhone OS 18_6`。[WebKit 官方说明](https://webkit.org/blog/17333/webkit-features-in-safari-26-0/)

修改 UA 不会改变 MAC 地址。抓包中的 wlan_user_mac 为 12 个零，无法据此判断服务端的校验策略。

## 手机端参考

### 小米 6：带机型字段的构造样例

以下 Android / Chrome 版本仅用于演示旧式 UA 的组成，没有本次实机抓包验证：

```text
Mozilla/5.0 (Linux; Android 9; MI 6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Mobile Safari/537.36
```

### 小米 10：带机型字段的构造样例

以下也是构造样例，不代表所有小米 10 系统或浏览器版本：

```text
Mozilla/5.0 (Linux; Android 10; Mi 10) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Mobile Safari/537.36
```

### 小米 17、OPPO A5：通用 Android Chrome 样例

没有这两款设备的实机抓包，下面提供符合 Chromium 精简格式的通用样例。它不携带具体机型，也不声称是这两款设备原生浏览器的实际 UA。若设备浏览器发送了机型信息，应优先复制实际认证请求中的完整值。

```text
Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36
```

### iPhone 17 等 iPhone：Safari 26.0 格式参考

下列字符串为 [WebKit 官方公布的 Safari 26.0 示例](https://webkit.org/blog/17333/webkit-features-in-safari-26-0/)，供 iPhone 17 等设备的格式选择参考，不是对某台 iPhone 17 的抓包记录。不要在其中手动加入 `iPhone 17`。

```text
Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Mobile/15E148 Safari/604.1
```

### 小米 8（Shell 默认示例）

Shell 的 `MOBILE_UA` 使用下方的小米 8 示例。Python 的默认值含小米 6 机型字段。若要在路由器上复现电脑测试时的请求，请将验证过的 UA 原样同步到 Shell。

```text
Mozilla/5.0 (Linux; Android 10; zh-cn; MI 8 Build/QKQ1.190828.002) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/115.0.5790.168 Mobile Safari/537.36 XiaoMi/MiuiBrowser/17.5.40216
```

## 电脑端参考

### Windows 10 / Windows 11：Chrome 格式样例

两个系统可能使用相同的系统字段。以下为依照 Chromium 格式构造的样例：

```text
Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36
```

### Windows 10 / Windows 11（两份脚本的默认 Edge 示例）

```text
Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/153.0.0.0 Safari/537.36 Edg/153.0.0.0
```

这是当前脚本自带的值，并非本次从电脑浏览器采集的记录。如要贴近自己的浏览器，应复制实际请求，不要将示例版本号视为当前版本。

### Mac：Chrome 格式样例

以下使用 Chromium 精简格式中的 macOS 字段；它不用于判断 Mac 的实际系统版本或 CPU 架构：

```text
Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36
```

### Linux 电脑：Chrome 格式样例

```text
Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36
```

## 在脚本中如何替换

打开 [src/login.py](../src/login.py) 或 [src/cqupt_login.sh](../src/cqupt_login.sh)。先通过 `DEVICE` 选择设备，再按需替换对应的 UA。两个 UA 变量可分别保存自己的浏览器信息，以后只改 `DEVICE` 就能切换。

| 认证类型 | Python 配置 | Shell 配置 | 修改哪一项 |
| --- | --- | --- | --- |
| 电脑端 | `DEVICE = "pc"` | `DEVICE='pc'` | `PC_UA` |
| 手机端 | `DEVICE = "mobile"` | `DEVICE='mobile'` | `MOBILE_UA` |

例如，使用手机端认证时，在 Python 配置区填写以下两项。

```python
DEVICE = "mobile"
MOBILE_UA = "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36"
```

在 Shell 中同步这两项。等号两边不留空格。

```sh
DEVICE='mobile'
MOBILE_UA="Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36"
```

`DEVICE` 同时决定账号前缀、`terminal_type`、`mac_type` 和使用哪一条 UA。单独替换 UA 字符串不会改变设备参数。具体取值见 [设备配置表](../README.md#选择认证设备)。

## 获取自己的真实认证请求

1. 在自己的设备上打开校园网认证页面。电脑浏览器可按 `F12` 打开开发者工具，进入“网络 / Network”，开启“保留日志 / Preserve log”。
2. 正常进行一次认证，查找发送到认证服务器的登录请求。v3.0 对应的路径为 `/eportal/portal/login`。
3. 在“请求标头 / Request Headers”中复制完整的 `User-Agent` 和 `Referer`，并核对认证接口、账号格式及其他请求参数。
4. 手机可使用设备支持的远程调试或抓包方式，查看自己设备发出的认证请求。浏览器控制台中的 `navigator.userAgent` 可辅助查看当前浏览器 UA，但最终以实际认证请求为准。
5. 将相关值写入电脑测试脚本，确认能正常认证和访问外网后，再更新路由器上的 Shell 配置。

分享示例时，请注明设备、系统、浏览器版本及认证结果。请勿分享完整请求 URL、Cookie、账号或密码，即使字段已经编码。
