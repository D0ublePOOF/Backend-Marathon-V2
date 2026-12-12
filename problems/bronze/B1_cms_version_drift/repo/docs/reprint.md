# 重印一篇已经签发的稿件

印厂记录稿号 story 和实际刊出时的 version。GET /press/v1/copy/{story}/{version} 返回这一次刊出的 story、version、title、body。第 1 版是初稿，第一次直接签发后第 2 版才是刊本。之后撤回、改题和再次刊发，各自占一个版号。报纸已经印出来，旧刊本在撤稿期间也能重印，查阅不会产生新修订。

所查稿号下没有这一版时返回 404 {"error":"no_copy"}。这一版存在却是草稿，返回 409 {"error":"not_printed"}。不同稿件都可以有第 2 版。
