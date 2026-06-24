# Codex 企业微信提醒

## 项目介绍

Codex 企业微信提醒是一个本地 Codex 辅助工具，用于在 Codex 完成一轮任务或需要人工批准操作时，通过企业微信群机器人发送提醒消息。

项目基于 Codex 本地集成能力实现：

- 使用 `notify` 接收 Codex 的 `agent-turn-complete` 任务完成事件。
- 使用 `PermissionRequest` hook 接收需要人工批准的工具调用事件。
- 使用企业微信官方群机器人 Webhook 发送消息。

它不会登录个人微信账号，也不会使用 Web 微信、扫码机器人或其他可能带来账号风险的方式。审批提醒会包含工具名称、工作目录和审批原因，但不会发送完整命令或工具参数，以降低敏感信息泄露风险。

## 安装指引

项目要求 Python 3.11 或更高版本。进入项目目录后，先安装本地包：

```powershell
python -m pip install -e .
```

然后执行安装命令，写入 Codex 本地配置、hook 配置和企业微信提醒配置：

```powershell
python -m codex_wx_reminder install --webhook-url "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_KEY" --mention-mobile "13800138000"
```

参数说明：

- `--webhook-url`：企业微信群机器人的 Webhook 地址，必填。
- `--mention-mobile`：需要被 @ 的手机号，可选。
- `--mention-policy`：@ 策略，可选，默认是 `approval_only`。
  - `approval_only`：仅审批提醒时 @ 指定手机号。
  - `always`：所有提醒都 @ 指定手机号。
  - `never`：不 @ 任何人。
- `--timeout-seconds`：发送企业微信消息的超时时间，默认 `5` 秒。

安装完成后，在 Codex 中打开 `/hooks`，检查并信任 `PermissionRequest` hook。Codex 需要用户确认后，非托管 hook 才会运行。

你也可以使用安装后的命令行工具进行检查和测试：

```powershell
codex-wx-reminder doctor
codex-wx-reminder send-test
```

如果没有使用控制台命令，也可以通过模块方式执行：

```powershell
python -m codex_wx_reminder doctor
python -m codex_wx_reminder send-test
```

安装过程会在 `CODEX_HOME` 指向的目录中写入配置；如果未设置 `CODEX_HOME`，则默认写入 `~/.codex`：

- `config.toml`：配置 Codex 的 `notify` 命令。
- `hooks.json`：添加 `PermissionRequest` 命令 hook。
- `wx-reminder.toml`：保存企业微信 Webhook 和提醒偏好。

如需临时覆盖 Webhook 地址，可以设置环境变量：

```powershell
$env:CODEX_WX_WEBHOOK_URL="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_KEY"
```
