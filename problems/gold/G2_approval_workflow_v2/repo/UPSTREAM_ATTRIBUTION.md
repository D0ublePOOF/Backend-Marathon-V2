# 审批工作台溯源

原题的 legacy_upstream 保留三份 Python 档案。conduit_db_ref.py 和 conduit_exc_ref.py 来自 gothinkster/flask-realworld-example-app；microblog_errors_ref.py 来自 miguelgrinberg/microblog。两份本地检出的 LICENSE 均为 MIT，分别附在 licenses/flask-realworld-MIT.txt 与 licenses/microblog-MIT.txt。

本版 Java 审批工作台、Python 表单规则、旧桌面模板卡、交班报表和验证套件为赛题新增实现。档案用于说明第一代工作台的 ORM 与异常包格式，现行服务启动时不加载它们。

档案摘录借鉴 [python-json-pointer](https://github.com/stefankoegl/python-json-pointer) 的 RFC 6901 取值约定（BSD-3-Clause）。本题独立实现路径解析，将它接到 Java 单据快照与 Python 档案签章上。
