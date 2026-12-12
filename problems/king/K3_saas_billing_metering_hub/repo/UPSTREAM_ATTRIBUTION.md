# 来源

旧版借鉴 Sanoy24/fastapi-ecommerce 的账目场景、Pallets Flask Celery 的异步任务和 epogrebnyak/abacus 的冲销概念。本版 Node 接入、Python 数据库服务、C++ 计价程序、SQL、套餐与磁带均由本次命题重新编写。

账册凭证的 `gateway/vendor/etag.js` 使用 jshttp/etag 的 `src/index.ts` 正文标识算法，修订 `ea49ad3e60e0`。改为 CommonJS 后从 HTTP 凭证输出链直接调用，随附 MIT 原许可 `gateway/vendor/LICENSE.etag`。

账期日历使用 moment/luxon `4262a38ded77` 的时区和本地日期、dateutil/dateutil `1ae807774053` 的递推月份序列、nlohmann/json `55f93686c015` 的 C++ JSON 编解码。分发的模块和头文件分别随附许可，服务直接调用这些代码。
分发版本对六条上游维护注释调整了表述，API 与实现保持原样。

批次移交的 YAML 解码、重新导出使用 nodeca/js-yaml `cc482e775913` 的 `index.js` 和 `lib/`，附 MIT 原许可。

催收分期组合了 Strata 的营业日约定和 Kill Bill 将调整与历史发票绑定的做法。计费、日历和原票仍走本题已有的 Node、Python 与 C++ 链路，Python 接入独立的催收分摊与回款表。新接口、累计整分、重放和变更语义按本题协议实现，未分发这两个项目的源码。 [Strata 的营业日约定（Apache-2.0）](https://github.com/OpenGamma/Strata/blob/main/modules/basics/src/main/java/com/opengamma/strata/basics/date/StandardBusinessDayConventions.java) · [Kill Bill 发票 API（Apache-2.0）](https://github.com/killbill/killbill-api/blob/master/src/main/java/org/killbill/billing/invoice/api/InvoiceUserApi.java)

参考 TigerBeetle 以不同交易保留预留与后续确认、撤销的处理背景。本题的联票分摊、双时点查账与跨簿通道为独立设计。[两阶段转账](https://docs.tigerbeetle.com/coding/two-phase-transfers/) · [项目和许可](https://github.com/tigerbeetle/tigerbeetle)
