# 客户分流规范

resolve 接收 tenant、environment、application、subject。三代入口对业务标识保留原始字符序列。业务键由调用方分配，重音组合、首尾空格、大小写均有意义。

跨系统分桶固定为 32 位 FNV-1a。依次输入 salt 与 subject，每段以四字节无符号大端 UTF-8 字节长度为前缀，再追加其 UTF-8 原始字节。初值 2166136261，每个字节先异或再乘 16777619，取低 32 位。无符号结果对 10000 取余得到 bucket。候选受众为 bucket 严格小于 weight 的客户；没有候选时统一使用稳定版。

响应返回原 subject、generation、release、bucket 与合成的 values。重启、不同柜台和不同版本客户端使用同一规格。
