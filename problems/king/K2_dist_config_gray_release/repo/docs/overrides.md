# 配置叠加与审计

每次 publish 的 config 可包含 global、environments、applications。global 是对象，后两者将环境名或应用名映射至对象。解析指定版本时，在开账 profile 与 defaults 的结果上叠加版本全局、环境、应用，后写的字段优先。对象递归合并，数组和标量整体替换，null 表示删除继承字段。空覆盖保留继承字段。版本内缺失的 scope 视为空对象，历史版本文档不会回填到新版。

plan 返回 generation、stable、candidate、weight、salt。history 以 target 读指定代际的原始计划。report 以 report 名返回注册的 columns、rows、title。两个柜台在一次提交成功之后发起的读取应看到至少该次提交。服务重启必须保留历史、工单和用户分组。
