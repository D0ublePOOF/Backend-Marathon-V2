# 来源

保留 Sanoy24/fastapi-ecommerce（MIT）的促销、多币种及税率迁移参考，位于 legacy_upstream。赛事的 FastAPI 与 SQLAlchemy 订单服务在此基础上扩展。C11 计价程序、门店交接、收银报表与测试为本次原创。

渠道分账参考 MoneyPHP 按比例分配最小货币单位的接口。赛题在折后订单、分行退款和两代收款台之间独立实现，金额使用整数分。MoneyPHP 采用 MIT。[MoneyPHP 金额分配](https://github.com/moneyphp/money/blob/master/src/Money.php)
