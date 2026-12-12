# 版本与来源

D1 延续旧题的支付清分及复式记账业务类别。本版 Node 接入、Python 账本、SQLite 查询、银行交接格式、示例与评测均为本题重新编写。本版没有分发旧题的第三方代码摘录，也没有引入新的上游源码。Node.js、Python 与 SQLite 使用裁判机现有运行时。

按账户回查冻结期末余额与借贷发生额的设计参考 [TigerBeetle 的账户余额历史](https://docs.tigerbeetle.com/reference/requests/get_account_balances/) 及其 [GitHub 项目](https://github.com/tigerbeetle/tigerbeetle)（Apache-2.0）。本题在原有双分录、日切水位和反向凭证上独立实现，不依赖 TigerBeetle 服务。
