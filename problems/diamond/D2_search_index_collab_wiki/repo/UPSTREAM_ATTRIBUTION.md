# 来源

上一代全文索引业务借鉴 bartdegoede/python-searchengine（MIT）和 borys25ol/fastapi-realworld-backend 的路由组织。此版 Node、Rust、SQL、历史协议与回放数据为赛事维护者重写。缓存中的 FastAPI RealWorld 修订未列单独许可声明。

## 实际运行依赖

- `olivernn/lunr.js` v2.3.9（MIT）。使用 GitHub 标签 `v2.3.9` 的 `lib/` 模块，标签对象 `3a7ddb22900d1b32ee90c6c91fa2202f37f96d1a`。`vendor/lunr/load.js` 负责离线加载源文件，保留 `vendor/lunr/LICENSE`。运行入口为编辑部相关性检索。
- `kpdecker/jsdiff` v5.2.0（BSD-3-Clause）。使用 npm `diff@5.2.0` 发布包的 CommonJS `lib/`，保留 `vendor/jsdiff/LICENSE`。运行入口为校样的分词、分行、分句和 Unicode 标量对比及事务外的补丁往返校核。

跨版批注定位参考 [ProseMirror 的位置映射](https://github.com/ProseMirror/prosemirror-transform/blob/master/src/map.ts)（MIT），借鉴插入边界的方向选择及逐步映射。这里独立实现逐版前后缀、三种位置单位，并与本题 SQLite 历史和 Rust 索引的词区间核对。
