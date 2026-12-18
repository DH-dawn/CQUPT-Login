# CQUPT-Login 更新日志

## v3.0

本次升级将 v2.0 按设备分开的脚本合并为 [Python 电脑测试脚本](src/login.py) 和 [Shell 路由器脚本](src/cqupt_login.sh)，并适配认证页面 `jsVersion=4.5.2`。升级时请使用新版脚本，按 [README 的升级步骤](README.md#从旧版升级) 迁移配置。

### 脚本与配置

| 项目 | v2.0 | v3.0 |
| --- | --- | --- |
| 设备选择 | 根据 `src/pc/` 或 `src/mobile/` 目录选择脚本 | 两份脚本都通过 `DEVICE` 选择 `pc` 或 `mobile` |
| 账号与运营商 | 在各份脚本中分别填写，各脚本默认运营商不同 | 账号密码默认留空，设备默认 `pc`，运营商默认 `telecom`。保留 `cmcc`、`telecom`、`unicom` |
| UA 配置 | 电脑端 Shell 的 curl 和 wget 使用不同 UA | Python 和 Shell 的 `MOBILE_UA` 统一使用小米 6 示例。脚本根据 `DEVICE` 选择对应的 UA，用于请求头和查询参数 |
| 运行方式 | Python 启动即认证，Shell 参考本地在线状态 | 默认先检查外网，增加 `--self-test` 离线自检和 `--login` 单次认证 |

`DEVICE` 只决定设备信息。`OPERATOR` 只决定账号中 `@` 后的运营商后缀。两者可以独立选择，具体组合见 [账号拼接规则](README.md#账号拼接规则)。

### 请求参数对照

两版均使用 GET。下列片段省略了凭据等字段，仅用于比较请求结构。

```text
v2.0  http://192.168.200.2:801/eportal/?c=Portal&a=login&callback=dr1003&…&jsVersion=3.3.3&v=…
v3.0  http://192.168.200.2:803/eportal/portal/login?callback=…&…&encrypt=1&v=…&lang=zh
```

v2.0 共 13 项。v3.0 保留其中 11 个参数名，删除 `c`、`a`，新增 15 个参数名。由于 `lang` 出现两次，实际共发送 27 项。以下值均按脚本编码前的内容列出，空值字段也保留在请求中。

| 字段 | v2.0 | v3.0 |
| --- | --- | --- |
| `c`、`a` | `Portal`、`login` | 移除，登录操作由路径 `/eportal/portal/login` 指定 |
| `callback`、`login_method` | `dr1003`、`1` | 原值不变，发送时编码 |
| `user_account`、`user_password` | 拼接后的账号、原始密码 | 分别做 Base64，再进行下文的字段编码 |
| `wlan_user_ip`、`wlan_user_mac` | 校园网出口 IPv4、`000000000000` | 原值规则不变，发送时编码 |
| `wlan_user_ipv6`、`wlan_ac_ip`、`wlan_ac_name` | 空值 | 仍为空值 |
| `jsVersion` | `3.3.3` | `4.5.2` |
| `v` | 自动生成 | 仍自动生成，保留十进制数字 |
| `is_base64encode`、`encrypt` | 无 | 均为 `1`，前者参与字段编码，后者原样追加 |
| `terminal_type`、`mac_type` | 无 | 电脑端分别为 `1`、`0`，手机端分别为 `2`、`1` |
| `user_agent` | 仅在请求头中提供 UA | 查询参数也携带相同的 UA |
| `program_index`、`page_index` | 无 | 读取 `PROGRAM_INDEX`、`PAGE_INDEX`，两种设备共用 |
| `operate`、`business_type` | 无 | `portal_login`、`1` |
| `wlan_vlan_id`、`enable_r3` | 无 | 均为 `0` |
| `authex_enable`、`uuid`、`rcn` | 无 | 均为空值 |
| `lang` | 无 | 第一处是编码后的 `zh-cn`，末尾再追加 `lang=zh` |

### 字段编码和请求头

1. 先拼接账号。电脑端使用 `,0,账号@运营商`，手机端使用 `,1,账号@运营商`。只有完整账号和密码需要先分别做 Base64。
2. 用校园网出口 IPv4 字符串计算异或值。从 `callback` 到 `page_index` 的 24 个字段都保留参数名，对非空值逐字节异或，再转成十六进制。IP、UA 和页面标识也参与这一处理。
3. 依次追加 `encrypt=1`、`v` 和 `lang=zh`。Python 保留毫秒时间戳对 10000 取余的做法。Shell 从使用 `RANDOM` 改为用当前秒数和进程号生成 10 至 9999 之间的值。

两端的 `Referer` 统一为 `http://192.168.200.2/`。HTTP 请求头中的 `User-Agent` 保留原字符串，查询参数中的 `user_agent` 是其编码结果。请参考 [UA 配置说明](docs/USER_AGENTS.md#在脚本中如何替换)。

### 认证结果与外网检测

旧版电脑端抓包中的 `result` 是字符串 `"1"`，新版电脑端和手机端的成功响应中均为数字 `1`。以下示例将中文转义还原为可读文本。

```text
v2.0  dr1003({"result":"1","msg":"认证成功"})
v3.0  dr1003({"result":1,"msg":"Portal协议认证成功！"})
```

- v2.0 判断认证结果时还会参考提示文字，或将 `result=0` 且消息为空视为已在线。旧 Shell 还兼容 `ret_code=2`。v3.0 检查 `dr1003(...)` 回调里的 `result`，数字 `1` 和字符串 `"1"` 均可识别。HTML 错误页和 HTTP 200 本身都不能证明认证成功。
- v2.0 检测外网时访问百度，主要依据 HTTP 状态码或 wget 的退出状态。v3.0 访问 `http://www.msftconnecttest.com/connecttest.txt` 并核对正文 `Microsoft Connect Test`，减少把登录页面误判成外网可用的情况。检测站点自身不可达时也可能触发重试。
- **手动认证**时，Python 的 `--login` 提交一次认证后检查外网，退出码按认证结果决定。Shell 收到成功回调后也会复查外网。若 Shell 收到其他 `dr1003` 回调但外网已通，会记录两项结果并正常退出。
- **默认运行**时，Python 循环检查外网，外网正常或认证成功后等待 60 秒，认证失败后等待 5 秒。Shell 每次只执行一轮，依靠 cron 调度，不再读取 `/tmp/cqupt_authed`。原来的 `/root/cqupt_login.sh` 路径可以继续使用。

### 路由器运行与日志

- Shell 用 `/tmp/cqupt_login.v3.lock` 目录和 PID 防止重复运行。`umask 077` 限制新建文件与目录的权限，`LC_ALL=C` 让 AWK 按字节处理输入。两项设置仅影响脚本及其子进程。
- 保留 `/tmp/cqupt_login.log`。旧版按行截取响应，可能把多行 HTML 全部写入日志。新版只记录认证结果与错误类别，日志超过 64 KiB 后，下次写入前将旧日志保存为 `/tmp/cqupt_login.log.old`。
- Shell 优先使用 curl，缺少时使用 wget。两份脚本均忽略常用的环境代理设置。未增加 Python 第三方依赖，路由器无需安装 Python。

### 验证范围

两类设备的浏览器抓包提供了请求格式和成功响应样例。离线测试覆盖两种设备、三家运营商和模拟的 curl、wget 请求。离线自检不访问校园网，也不验证个人账号。实际认证、掉线重连及不同固件上的运行效果仍需实测。
