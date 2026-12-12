# 本机分发

先启动接收端，设置 CALLBACK_RECEIVER_PORT 为其回环端口，再运行 `java tools/Launch.java dispatch.Server`。分发器返回 PORT 后的实际监听端口。接口使用 application/x-www-form-urlencoded。接收端只需处理 POST /receive 的 JSON，把正常回执作为 HTTP 状态码返回。
