# 值班台

使用 /desk/v2 查询本人菜单，/handset/v1 生成移动端选择表，/desk/action/{code} 查询单项。服务读取 DIRECTORY_SOURCE（默认 directory/handbook.json）；外部员工目录以 HS256 签发会话，iss=staff-directory、aud=desk、sub 为工号、tenant 为组织。服务与签发端通过 DIRECTORY_SIGNING_KEY 配置密钥。
