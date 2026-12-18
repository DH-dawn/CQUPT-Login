# CQUPT-Login v3.0

重庆邮电大学校园网认证脚本，适配抓包中使用的 Portal 4.5.2 登录页面。电脑上用 Python 测试，ImmortalWrt / OpenWrt 路由器上只需部署一份 Shell 脚本，由 cron 定时运行，减少对路由器存储和内存的占用。

> 本项目仅供学习和技术交流。请在授权的校园网环境使用，阅读[免责声明](#免责声明)。v3.0 已按两端的浏览器成功请求做离线核对，脚本的校园网实测待完成。请先手动验证，再启用计划任务。

[版本变化](CHANGELOG.md) · [请求头示例](docs/USER_AGENTS.md) · [路由器部署](#路由器部署) · [查看日志](#查看日志)

## 从旧版升级

1. 暂停旧版计划任务，保留一份能回退的脚本。下载 v3.0 时，请把测试用副本放在仓库外，避免提交个人配置。
2. 选定电脑端或手机端，把自己的账号、密码和运营商填入新脚本。旧版的 `801` 端口、请求路径和参数格式都已变化，请勿直接沿用旧请求。
3. 先离线自检，再接入校园网手动认证。浏览器能访问外网后，恢复一条计划任务。原来使用 `/root/cqupt_login.sh` 的任务无需改路径。

## 选择认证设备

电脑测试使用 [src/login.py](src/login.py)，路由器部署使用 [src/cqupt_login.sh](src/cqupt_login.sh)。两份脚本都支持电脑端和手机端认证。只需在所用脚本的配置区设置 `DEVICE`，其他设备参数会自动匹配。

| DEVICE | 认证类型 | 账号前缀 | terminal_type | mac_type | 使用的 UA |
| --- | --- | --- | --- | --- | --- |
| `pc`（默认） | 电脑端 | `,0,` | 1 | 0 | `PC_UA` |
| `mobile` | 手机端 | `,1,` | 2 | 1 | `MOBILE_UA` |

`DEVICE` 只接受小写的 `pc` 或 `mobile`。从电脑测试迁移到路由器时，请把设备类型、账号信息和对应的 UA 同步到 Shell 配置区。更改设备后保存并重新运行脚本，路由器上的 cron 路径无需调整。

脚本负责恢复认证状态，Wi-Fi 或 WAN 断开时需先恢复网络连接。

### 账号拼接规则

| 运营商 | OPERATOR | 电脑端 | 手机端 |
| --- | --- | --- | --- |
| 移动 | `cmcc` | `,0,账号@cmcc` | `,1,账号@cmcc` |
| 电信 | `telecom` | `,0,账号@telecom` | `,1,账号@telecom` |
| 联通 | `unicom` | `,0,账号@unicom` | `,1,账号@unicom` |

`USERNAME` 只填账号本身，保留开头的零。两份脚本默认选择电信，使用其他运营商请修改 `OPERATOR`。三个选项均已纳入离线测试，实际可用性取决于账号与学校配置。

### 请求头与认证参数

请尽量使用自己设备成功登录时的 User-Agent。电脑端修改 `PC_UA`，手机端修改 `MOBILE_UA`。每份脚本从同一个变量生成 HTTP 请求头和 `user_agent` 参数。手机端 Python 保留小米 6 示例，Shell 保留小米 8 示例，部署时可同步为同一个已验证的值。详见[设备 UA 与替换方法](docs/USER_AGENTS.md)。

v3.0 向 `http://192.168.200.2:803/eportal/portal/login` 发送 GET 请求。账号和密码分别做 Base64 编码，再按出口 IPv4 计算的值对参数进行异或和十六进制转换。脚本保留了成功请求中的空字段和两处 `lang`，并自动生成 `v`。`PROGRAM_INDEX` 和 `PAGE_INDEX` 来自两次相同的页面配置，学校更新认证页面后可能需要重新核对。

**这些处理可逆，HTTP 连接没有 TLS 保护。** 脚本中的配置也是明文。请勿公开已填写的脚本、完整 URL、Cookie 或抓包。日志不输出密码、完整请求或原始响应。使用 wget 时，带参数的 URL 可能出现在本机进程列表中。请勿开启 `sh -x`。

## 电脑测试

在包含 [requirements.txt](requirements.txt) 的目录中安装依赖。需要 Python 3.8 或更新版本和 `requests`。以下示例使用 Windows，Linux / macOS 可将 `python` 换为 `python3`。

```powershell
python -m pip install -r requirements.txt
python src/login.py --self-test
```

`--self-test` 仅使用内置虚拟数据，不连接外网或认证服务器。在准备实测的副本顶部填写配置。

```python
USERNAME = "你的账号"
PASSWORD = "你的密码"
# 运营商选择：移动填 cmcc，电信填 telecom，联通填 unicom
OPERATOR = "telecom"
# 认证设备：电脑端填 pc，手机端填 mobile
DEVICE = "pc"
```

测试手机端时改为 `DEVICE = "mobile"`。接入校园网后，执行一次认证。

```powershell
python src/login.py --login
```

`--login` 会提交一次认证并检查外网，退出码按 Portal 认证结果决定。省略参数时持续检测，正常间隔 60 秒，认证失败后默认等待 5 秒。使用 `KEEP_ALIVE_INTERVAL` 和 `RETRY_INTERVAL` 调整间隔。按 Ctrl+C 停止，日志输出到终端。

## 路由器部署

### 1. 配置 src/cqupt_login.sh

固件需提供 `/bin/sh`、`ip route get`、awk、grep、sed、head、tail、tee、wc 等常用命令。优先使用 curl，缺少时使用支持 `-U`、`-T`、`--header` 的 wget。无需额外安装 base64 或 xxd。

```sh
USERNAME='你的账号'
PASSWORD='你的密码'
# 运营商选择：移动填 cmcc，电信填 telecom，联通填 unicom
OPERATOR='telecom'
# 认证设备：电脑端填 pc，手机端填 mobile
DEVICE='pc'
```

等号两侧不要加空格。请保留单引号，密码中有英文单引号时可参考 `PASSWORD='abc'\''def'`，它表示 `abc'def`。不要在字段中插入换行。

### 2. 上传到路由器

在电脑上进入项目根目录，把示例中的 `192.168.1.1` 改成路由器管理地址。两种认证方式都上传同一份 Shell 脚本。

```sh
scp -O src/cqupt_login.sh root@192.168.1.1:/root/cqupt_login.sh
ssh root@192.168.1.1
```

`-O` 使用传统 SCP 协议。也可用 WinSCP 选择 SCP 和二进制传输，登录时使用路由器的 SSH 管理密码。请保留 UTF-8 无 BOM 和 LF 换行。脚本放在 `/root`，不要把唯一的脚本放在重启会清空的 `/tmp`。

### 3. 自检并手动认证

在路由器 SSH 终端运行以下命令。这一步只处理换行、设置权限及做离线检查。

```sh
sed -i 's/\r$//' /root/cqupt_login.sh
chmod 700 /root/cqupt_login.sh
sh -n /root/cqupt_login.sh
/root/cqupt_login.sh --self-test
```

确认路由器已连接校园网后，再执行一次真实登录。

```sh
/root/cqupt_login.sh --login
```

### 4. 每分钟检查外网

手动验证成功后，通过 LuCI 的“系统 → 计划任务”或 SSH 中的 `crontab -e` 添加下面一行。任选一种方式，在行末按一次回车后保存。定时任务不要加 `--login`，否则每分钟都会主动请求认证。

```cron
* * * * * /root/cqupt_login.sh >/dev/null 2>&1
```

在路由器上启用 cron 并核对任务。可参考 [OpenWrt cron 文档](https://openwrt.org/docs/guide-user/base-system/cron)。

```sh
/etc/init.d/cron enable
/etc/init.d/cron restart
crontab -l
```

脚本每次运行只检查一轮。外网可用时静默退出，检测失败时尝试认证。脚本使用 `/tmp/cqupt_login.v3.lock` 目录，避免重复执行。v3.0 不再读取旧的 `/tmp/cqupt_authed` 文件。

## 查看日志

```sh
# 最近 50 行
tail -n 50 /tmp/cqupt_login.log
# 持续查看，按 Ctrl+C 退出
tail -f /tmp/cqupt_login.log
# 排查 cron 调度
logread -e cron
```

认证日志位于路由器内存中，重启后清空。当前文件超过 64 KiB 后，下次写入前保留一份 `/tmp/cqupt_login.log.old`。cron 的输出重定向不影响脚本写日志。外网一直可用时，可能没有新日志。

## 如何判断认证成功

浏览器成功响应示例为 `dr1003({"result":1,"msg":"Portal协议认证成功！"})`。脚本识别数字 `1` 或字符串 `"1"`。仅凭 HTTP 200 无法判断认证结果。

| 现象 | 建议检查 |
| --- | --- |
| 无法获取校园网出口 IPv4 | 在路由器运行 `ip route get 192.168.200.2`，确认能看到正确的 `src` 地址 |
| 收到 HTML 或未知响应 | 检查是否仍在运行旧版脚本，再核对登录页接口、版本和两个页面标识 |
| 认证未通过 | 暂停定时任务，核对账号、密码、运营商，再用浏览器手动确认 |
| 认证成功但外网检测失败 | 检查浏览器能否上网，以及 `http://www.msftconnecttest.com/connecttest.txt` 是否能返回 `Microsoft Connect Test`。单个检测站点异常也可能触发重试 |
| 已联网但想验证新配置 | 手动运行对应脚本的 `--login`，不要把该选项加入 cron |

## 开发与验证

在项目根目录执行 `python -m unittest discover -s tests`。离线测试使用虚拟数据和模拟响应，不需要校园网。许可证见 [LICENSE](LICENSE)。

## 免责声明

本项目仅供学习、研究与技术交流使用。使用者应自行确认其使用行为符合相关法律法规，以及所在学校和网络服务提供方的管理规定，并仅在获得合法授权的环境中使用。

本项目按“现状”提供，不保证其功能、稳定性或兼容性。因使用、修改或部署本项目产生的账号异常、网络中断、数据损失及其他后果，由使用者自行评估并承担。在法律允许的范围内，本项目作者、原作者及贡献者不承担由此产生的相关责任。

使用本项目前，请充分了解其工作原理及可能产生的影响；如不同意上述说明，请勿使用。
