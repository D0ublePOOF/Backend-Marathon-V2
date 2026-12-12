# 题库来源与本地缓存

本表按 `_upstream_cache/` 的实际 Git HEAD 记录。缓存包含上一版题库的业务参考项目。新写的跨语言运行时、协议、故障场景和官方修复由赛事维护者实现。每题仓库根目录的 `UPSTREAM_ATTRIBUTION.md` 记录该版实际保留的参考源码或设计来源。

| 缓存目录 | GitHub 来源 | 本地修订 | 缓存可核对的许可 | 旧版业务来源 |
|---|---|---|---|---|
| flask-tutorial | [pallets/flask](https://github.com/pallets/flask) | 49943b5a9441 | BSD-3-Clause，教程含 LICENSE.txt | B1、S3、K3 |
| flask-realworld | [flask-realworld-example-app](https://github.com/gothinkster/flask-realworld-example-app) | 4b95fb2227df | MIT，LICENSE | B1、G2 |
| urltrack | [MN-company/UrlTrack](https://github.com/MN-company/UrlTrack) | f4d9a173d214 | MIT，LICENSE | B2 |
| api-lab | [ksingh11/API-Lab](https://github.com/ksingh11/API-Lab) | 96bfeca6611c | MIT，README 声明 | B2、S3、K2 |
| task-manager-api | [pgmorgan/task-manager-api](https://github.com/pgmorgan/task-manager-api) | d2d62ae58caf | ISC，package.json 声明 | B3 |
| express-examples | [expressjs/express](https://github.com/expressjs/express) | 43fca52d28a4 | MIT，LICENSE | B3、G3、D3 |
| fastapi-ecommerce | [Sanoy24/fastapi-ecommerce](https://github.com/Sanoy24/fastapi-ecommerce) | de62d21d7b80 | MIT，pyproject.toml 与 README 声明 | S1、G1、D1、K1、K3 |
| community-board | [community-resource-board](https://github.com/vijayshikhare/community-resource-board) | 4e5d2a4de3f2 | MIT，LICENSE | S2、D3 |
| node-express-realworld | [node-express-realworld-example-app](https://github.com/gothinkster/node-express-realworld-example-app) | 30b68e1e8814 | MIT，package.json 声明 | S2 |
| fastapi-realworld | [fastapi-realworld-backend](https://github.com/borys25ol/fastapi-realworld-backend) | 55111c6b3354 | 缓存根目录、README 和项目元数据未列许可；旧表标为 MIT | G1、D2、K1、K2 |
| microblog | [miguelgrinberg/microblog](https://github.com/miguelgrinberg/microblog) | a975ef648643 | MIT，LICENSE | G2 |
| rate-limiter-gateway | [rate-limiter-api-gateway](https://github.com/Durga1534/rate-limiter-api-gateway) | b39ea1995f75 | MIT，LICENSE | G3、K2 |
| abacus-ledger | [epogrebnyak/abacus](https://github.com/epogrebnyak/abacus) | f3b362cb8777 | GPL-3.0，LICENSE | D1、K1、K3 |
| py-tiny-search | [python-searchengine](https://github.com/bartdegoede/python-searchengine) | c76ebb6b4b9c | MIT，LICENSE.txt | D2 |
| jshttp-etag | [jshttp/etag](https://github.com/jshttp/etag) | ea49ad3e60e0 | MIT，LICENSE | G1 仓站交班条件读取、K1 证据卷、K3 账册凭证正文校验 |
| launchdarkly-js-core | [launchdarkly/js-core](https://github.com/launchdarkly/js-core) | abadec231e9b | Apache-2.0，LICENSE | 灰度实现参考，缓存仅检出许可和分桶源码 |
| lunr-v2.3.9.tar.gz | [olivernn/lunr.js](https://github.com/olivernn/lunr.js) | v2.3.9，标签对象 3a7ddb22900d | MIT，LICENSE | D2 编辑部相关性检索 |
| diff-5.2.0.tgz | [kpdecker/jsdiff](https://github.com/kpdecker/jsdiff) | npm diff@5.2.0 | BSD-3-Clause，LICENSE | D2 历史文本校样和补丁往返 |
| luxon | [moment/luxon](https://github.com/moment/luxon) | 4262a38ded77 | MIT，LICENSE.md | K3 时区、当地日历与跨年规则 |
| dateutil | [dateutil/dateutil](https://github.com/dateutil/dateutil) | 1ae807774053 | Apache-2.0 及历史 BSD-3-Clause 声明，LICENSE | K3 出账递推月序列 |
| nlohmann-json-public | [nlohmann/json](https://github.com/nlohmann/json) | 55f93686c015 | MIT，LICENSE.MIT | K3 原生账期协议 JSON 手续 |
| js-yaml | [nodeca/js-yaml](https://github.com/nodeca/js-yaml) | cc482e775913 | MIT，LICENSE | K3 批次移交单解析与导出 |
| ajv-release-bundles / ajv-8.17.1.tgz | [ajv-validator/ajv](https://github.com/ajv-validator/ajv) | npm 8.17.1，9050ba1359fb | MIT，LICENSE | K2 三代配置发布包的 JSON Schema 校验 |
| ajv-release-bundles / fast-uri-3.0.6.tgz | [fastify/fast-uri](https://github.com/fastify/fast-uri) | npm 3.0.6，d40b400b0d13 | BSD-3-Clause，LICENSE | K2 发布包 schema 引用解析 |
| ajv-release-bundles / fast-deep-equal-3.1.3.tgz | [epoberezkin/fast-deep-equal](https://github.com/epoberezkin/fast-deep-equal) | npm 3.1.3，d807ffc5013e | MIT，LICENSE | K2 发布包 schema 比对 |
| ajv-release-bundles / json-schema-traverse-1.0.0.tgz | [epoberezkin/json-schema-traverse](https://github.com/epoberezkin/json-schema-traverse) | npm 1.0.0，6b45983cd762 | MIT，LICENSE | K2 发布包 schema 遍历 |

B1 随保留的采编参考源码附上 Flask 教程与 Conduit 的原许可文本。S1 保留营销、多币种、税率迁移的历史参考文件。B2、B3、S2、S3 的服务和协议已重新编写。进阶 G1 的仓站交班状态实际调用 jshttp/etag。旧版电商及 RealWorld 参考片段已从该题发题副本移除。G2 保留 Conduit 与 Microblog 的三份参考和对应许可文本。G3 保留网关 TypeScript 参考与 MIT 许可。精通与宗师的业务服务和协议为本轮命题实现。K1 的证据卷使用 jshttp/etag。K2 发布包入口实际调用 Ajv 2020-12 及其依赖。D2 编辑部采用 Lunr 与 jsdiff。K3 账期计算采用 Luxon、dateutil、nlohmann/json，移交单采用 js-yaml，凭证下载调用移植的 jshttp/etag。各题随分发的源码保留许可。

正式赛程从 `problems/` 装载当期仓库。对应的 `UPSTREAM_ATTRIBUTION.md` 单独说明实际分发的参考代码、历史业务借鉴和新写实现。

当前发题副本中的实际分发范围以各题归属文件为准。

## 本轮新增的 GitHub 组合

表中给出新增的源码或设计依据。完整分发范围与许可文本以各题发题目录内的 `UPSTREAM_ATTRIBUTION.md` 为准。

| 题号 | 接入本题的业务 | 新增参考与许可 |
|---|---|---|
| B1 | 稿件修订与纸刊签发 | [wagtail/wagtail](https://github.com/wagtail/wagtail/blob/main/docs/reference/settings.md)（BSD-3-Clause） |
| B2 | 短链归一化与印厂校样 | [sindresorhus/normalize-url](https://github.com/sindresorhus/normalize-url/blob/main/readme.md)（MIT） |
| B3 | 泳道容量、移栏与批量验收 | [kanboard/kanboard](https://github.com/kanboard/kanboard/blob/main/app/Model/ColumnModel.php)（MIT） |
| S1 | 分次退款与跨渠道分账 | [moneyphp/money](https://github.com/moneyphp/money/blob/master/src/Money.php)（MIT） |
| S2 | 分部岗位替换与多端菜单 | [apache/casbin-node-casbin](https://github.com/apache/casbin-node-casbin/blob/master/src/rbac/defaultRoleManager.ts)（Apache-2.0） |
| S3 | 补发幂等与原投递回单 | [svix/svix-webhooks](https://github.com/svix/svix-webhooks)（MIT） |
| G1 | 仓站封卷、分页与条件读取 | [jshttp/fresh](https://github.com/jshttp/fresh/tree/v2.0.0)（MIT） |
| G2 | 档案摘录、签收与打印版式 | [stefankoegl/python-json-pointer](https://github.com/stefankoegl/python-json-pointer)（BSD-3-Clause） |
| G3 | 滑动窗口、冷却与交班差额 | [nodeshift/opossum](https://github.com/nodeshift/opossum/blob/main/lib/status.js)（Apache-2.0） |
| D1 | 冻结周转与跨日清分 | [tigerbeetle/tigerbeetle](https://github.com/tigerbeetle/tigerbeetle)（Apache-2.0） |
| D2 | 跨版批注映射与索引交接 | [ProseMirror/prosemirror-transform](https://github.com/ProseMirror/prosemirror-transform/blob/master/src/map.ts)（MIT） |
| D3 | 订阅确认水位与跨卷回查 | [nats-io/nats-server](https://github.com/nats-io/nats-server/blob/main/server/consumer.go)（Apache-2.0） |
| K1 | 原销售出库与跨仓尾差 | [brick/money](https://github.com/brick/money/blob/main/src/Money.php)（MIT） |
| K2 | 历史灰度决策、上下文路径与发布包 | [open-feature/flagd](https://github.com/open-feature/flagd)（Apache-2.0）、[qri-io/jsonpointer](https://github.com/qri-io/jsonpointer)（MIT） |
| K3 | 跨历法出账、催收分期与历史报表 | [OpenGamma/Strata](https://github.com/OpenGamma/Strata/blob/main/modules/basics/src/main/java/com/opengamma/strata/basics/date/StandardBusinessDayConventions.java)（Apache-2.0）、[killbill/killbill-api](https://github.com/killbill/killbill-api/blob/master/src/main/java/org/killbill/billing/invoice/api/InvoiceUserApi.java)（Apache-2.0） |

## 这次重排用例时参考的故障

- 一笔跨仓费用逐格取整后，仓库签收总额与费用单总额可能对不上。K1 要同时对齐两套总额，遇到多张可行表时还要比较精确误差。保留行列合计的取整问题有公开讨论。[Stack Overflow 的矩阵取整问题](https://stackoverflow.com/questions/24600499/rounding-a-matrix-preserving-row-and-column-totals)
- 一张更正单可以今天才收到，却从上月开始生效。K1 归档时需要分开看业务日期和当时已经收到的单据。Formance Ledger 的协议也分别记录生效日期和入账日期。[Formance 的双时间账务约定](https://docs.formance.com/reference/api/conventions)
- 日志切换后，同一偏移量可能已经指向另一条记录。D3 历史游标的题材参考了 Kafka 消费端按分区代次核对旧偏移量的做法。[Apache Kafka KIP-320](https://cwiki.apache.org/confluence/spaces/KAFKA/pages/87295403/KIP-320%2BAllow%2Bfetchers%2Bto%2Bdetect%2Band%2Bhandle%2Blog%2Btruncation) · [Kafka 消费端实现](https://github.com/apache/kafka/blob/trunk/clients/src/main/java/org/apache/kafka/clients/consumer/internals/SubscriptionState.java)
- SQLite 的两个连接可以从同一份旧值出发。重试写入涉及外部动作时，要分别核对最终数据和动作发生了几次。这个故障形态用于核对 K1 的跨柜台重放和 D1 的并发首签。[Stack Overflow 的 SQLite WAL 读改写案例](https://stackoverflow.com/questions/66924493/sqlite-wal-mode-and-read-modify-write-operations-with-side-effects)
- 多个实例在同一毫秒生成相同号码，是 LINUX DO 讨论中一位使用者实际遇到的问题。题库取其中的“两个入口同时看到同一个业务身份”设计竞争场景。D3 的并发封卷还要查留下了几份历史记录。[LINUX DO 的多实例重复编号案例](https://linux.do/t/topic/43719/20)
- 冻结数据经过序列化后，中文字符的字节长度和字符个数可能不同。K3 的账证下载核对实际响应正文的实体标签。K2 的历史分桶核对发布版本、输入身份和重放结果。两项的上游实现和协议依据可分别查阅。[jshttp/etag 的实体验证规则](https://github.com/jshttp/etag) · [LaunchDarkly 的分桶规则](https://github.com/launchdarkly/LaunchDarkly-Docs/blob/main/src/content/topics/sdk/concepts/flag-evaluation-rules.mdx)

## K1 月末对账的新场景

- 仓库先发出缺货件，收货补价后再退货，旧系统可能取错退回的成本。Odoo 有对应的修复记录。海桐据此设计了先发后补、退回再售和关账后补价的账务案例。[Odoo 的退货估价修复](https://mergebot.odoo.com/odoo/odoo/pull/88172)
- 银行对账要把一张回单同营业账里的收付逐笔对上，只有可确认的款项才能过账。海桐使用自行规定的整单匹配顺序、人工认领和历史底稿。[Business Central 银行对账说明](https://learn.microsoft.com/en-us/dynamics365/business-central/bank-how-reconcile-bank-accounts-separately)
- GS1 EPCIS 用输入和输出批次记录混装、加工等转换，也有更正旧事件的表示方法。题中的件数上下限、出证明细和冻结规则由海桐的公开手册规定。[GS1 转换事件定义](https://ref.gs1.org/epcis/TransformationEvent) · [GS1 的混装记录示例](https://github.com/gs1/EPCIS/blob/master/JSON/Example_9.6.4-TransformationEvent.jsonld)

## K1 召回追偿

Odoo 的部分核销案例记录了同一批凭据在不同结算顺序下出现不同的剩余金额。海桐用这个故障现象设计报价和重印的交接场景。召回件数、赔付顺序和三份账的截止按本题的业务手册执行，相关实现由题库作者编写。[Odoo 的部分核销问题](https://github.com/odoo/odoo/issues/37469)

## 联保卷和互助基金

一张付款凭证事后更改分摊，原付款与账簿记录可能对不上。海桐把这类问题用在换签后重算基金及重印原卷的场景。份额、到期次序和签卷的具体规则见题内约款，项目未引入 ERPNext 的代码。[ERPNext 付款分摊更正案例](https://github.com/frappe/erpnext/issues/55226)

按份额分整分时，MoneyPHP 的金额分配实现处理了余数。海桐的共有货损以整箱计价，再将整分归给持有该箱的货主；代码由题库作者编写。[MoneyPHP 的金额分配实现](https://github.com/moneyphp/money/blob/master/src/Money.php)
 
## 本次观察席和银行托收的参考背景

K2 的原签、减席通知、逐组搬席及历史柜机档案为本题设计。跨班人员同时受时间窗和资源限制的建模，可参照 Google 的排班实例。[OR-Tools 排班](https://developers.google.com/optimization/scheduling/employee_scheduling) · [GitHub 项目](https://github.com/google/or-tools)

K3 的逐票销账、双时点重算和双簿通道为本题设计。资金操作用独立凭证记录后续确认或撤销的背景可参照 TigerBeetle。[两阶段转账](https://docs.tigerbeetle.com/coding/two-phase-transfers/) · [GitHub 项目](https://github.com/tigerbeetle/tigerbeetle)
