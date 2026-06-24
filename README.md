# Codex 企业微信提醒

## 项目介绍

Codex 企业微信提醒是一个本地 Codex 辅助工具，用于在 Codex 完成一轮任务或需要人工批准操作时，通过企业微信群机器人发送提醒消息。

项目基于 Codex 本地集成能力实现：

- 使用 `notify` 接收 Codex 的 `agent-turn-complete` 任务完成事件。
- 使用 `PermissionRequest` hook 接收需要人工批准的工具调用事件。
- 使用企业微信官方群机器人 Webhook 发送消息。

它不会登录个人微信账号，也不会使用 Web 微信、扫码机器人或其他可能带来账号风险的方式。审批提醒会包含工具名称、工作目录和审批原因，但不会发送完整命令或工具参数，以降低敏感信息泄露风险。

## 安装指引

要求 Python 3.11 或更高版本。进入项目目录后执行：

```powershell
python -m pip install -e .
python -m codex_wx_reminder install --webhook-url "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=YOUR_KEY" --mention-mobile "13800138000"
```

常用参数：

- `--webhook-url`：企业微信群机器人 Webhook，必填。
- `--mention-mobile`：需要被 @ 的手机号，可选。
- `--mention-policy`：@ 策略，可选，默认 `approval_only`，可选值为 `approval_only`、`always`、`never`。
- `--timeout-seconds`：发送超时时间，默认 `5` 秒。

安装完成后，在 Codex 中打开 `/hooks`，检查并信任 `PermissionRequest` hook。Codex 需要用户确认后，非托管 hook 才会运行。

检查和测试：

```powershell
codex-wx-reminder doctor
codex-wx-reminder send-test
```
