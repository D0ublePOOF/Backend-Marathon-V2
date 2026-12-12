# 日结交班

财务复核先运行 `python journal/extract.py book.sqlite treasury` 获取开户与期末余额，再运行 `python journal/extract.py book.sqlite repair_desk` 查找分录残差。除控制账户外，期末余额应可按期初及当日交易逐户复算。数据平台使用制表符分隔的 `fee_bureau` 交接单，清结算台通过 `merchant_reversal` 查找原票与撤销票。报表接受 Unicode 账户名与票号。跨日任务在一笔写入获得确认后可以立即重启。
