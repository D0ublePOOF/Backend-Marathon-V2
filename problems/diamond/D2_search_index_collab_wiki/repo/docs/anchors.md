# 跨版批注定位

POST /editorial/anchor/{doc} 将 from 版 at 位置移到 to 版。from、to 是正的 JSON 安全整数，to >= from。at 是非负安全整数，unit 是 scalar（默认）、utf16 或 byte。bias 是 left 或 right（默认），可选 word 为字符串。参数非法返回 422 和 error=packet；缺少任何一版返回 404 和 error=revision；范围内有退稿则返回 409、error=retired 和最早退稿的 rev。at 越过正文、落在 UTF-8 字符或 UTF-16 代理对中间，返回 422 和 error=range。

逐版用 Unicode 码点比较，先取最长共同前缀，再取剩余部分的最长共同后缀，中间视为一次替换。替换前保留原位置，替换后按长度差平移。替换两侧端点落在各自对应的新端点，严格位于旧区间内部的点标为 deleted，并按 bias 靠向新左或右端。纯插入处也按 bias 选边，但不计删除。每一版都接着上一版的结果继续算，哪一步曾经删除就保留总 deleted。返回 doc/from/to/at/unit/bias，mapped 以请求的单位表示。steps 每步给出 rev、start、end、after、mapped、deleted，步内位置全用码点。同版映射没有步骤。

可选 word 用于核对目标位置上的原生索引词。仅当目标是该文当前版本且当前位置落在匹配词的 UTF-8 字节区间 [start,stop) 时，hit 返回普通 search 的那一行（保留原文大小写）。缺省、历史版或未命中时 hit 为 null。查询在同一数据库快照中完成，不改写正文或索引。
