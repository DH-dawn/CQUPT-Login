# CQUPT-Login v3.0

## 这次更新

- [Python](src/login.py) 和 [Shell](src/cqupt_login.sh) 各保留一份，均适配 Portal 4.5.2，登录地址改为 `:803/eportal/portal/login`。
- 配置区加入 `DEVICE`。填写 `pc`（默认）或 `mobile` 即可切换账号前缀、terminal_type、mac_type 和 UA，保留移动、电信、联通选项。请求头和查询参数使用同一份 UA。
- 增加 `--self-test` 离线检查和 `--login` 单次认证。Python 默认持续检测，Shell 由 cron 定时调度。
- 外网检测核对响应正文。认证成功要求明确的 result 值，避免将 HTML 错误页识别为登录成功。
- 默认凭据留空。日志不再保存完整响应，路由器端限制日志大小并保留上一份记录。

## 升级和验证

暂停旧任务，按 [README](README.md) 迁移配置并先运行离线自检。原计划任务仍可使用 `/root/cqupt_login.sh`。请勿将 `--login` 加进计划任务。

版本依据为电脑端与手机端的成功请求样本。离线测试覆盖两类终端与三家运营商的请求构造。实际登录、断线重连及不同固件的兼容性仍需在校园网环境验证。
