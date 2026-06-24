import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from codex_wx_reminder.config import AppConfig
from codex_wx_reminder.notification import Notification
from codex_wx_reminder.wecom import send_wecom_text


class RecordingHandler(BaseHTTPRequestHandler):
    payloads = []
    status = 200
    response = {"errcode": 0, "errmsg": "ok"}

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        body = self.rfile.read(length)
        self.__class__.payloads.append(json.loads(body.decode("utf-8")))
        self.send_response(self.__class__.status)
        self.end_headers()
        self.wfile.write(json.dumps(self.__class__.response).encode("utf-8"))

    def log_message(self, format, *args):
        return


def run_server(server):
    server.serve_forever(poll_interval=0.01)


def test_send_wecom_text_posts_text_payload():
    RecordingHandler.payloads = []
    RecordingHandler.status = 200
    RecordingHandler.response = {"errcode": 0, "errmsg": "ok"}
    server = HTTPServer(("127.0.0.1", 0), RecordingHandler)
    thread = threading.Thread(target=run_server, args=(server,), daemon=True)
    thread.start()

    config = AppConfig(webhook_url=f"http://127.0.0.1:{server.server_port}/webhook")
    notification = Notification(kind="approval", content="hello", mention_mobiles=["13800138000"])

    result = send_wecom_text(config, notification)

    server.shutdown()
    thread.join(timeout=2)
    assert result.ok is True
    assert RecordingHandler.payloads == [
        {
            "msgtype": "text",
            "text": {
                "content": "hello",
                "mentioned_mobile_list": ["13800138000"],
            },
        }
    ]


def test_send_wecom_text_reports_http_error_without_raising():
    RecordingHandler.payloads = []
    RecordingHandler.status = 500
    RecordingHandler.response = {"errcode": 1, "errmsg": "failed"}
    server = HTTPServer(("127.0.0.1", 0), RecordingHandler)
    thread = threading.Thread(target=run_server, args=(server,), daemon=True)
    thread.start()

    config = AppConfig(webhook_url=f"http://127.0.0.1:{server.server_port}/webhook")
    notification = Notification(kind="completion", content="hello")

    result = send_wecom_text(config, notification)

    server.shutdown()
    thread.join(timeout=2)
    assert result.ok is False
    assert "HTTP 500" in result.message
