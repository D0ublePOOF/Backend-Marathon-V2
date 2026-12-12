# 合作方歇班与值班台预计投递单

接收方可给一个租户的一种通知开歇班票。POST /outbox/quiet 收表单 tenant、topic、ticket、from、until。首尾空白按普通通知习惯处理，标签、票号保留大小写。时间沿用带时区的 UTC 整秒约定。停收到 from（含）至 until（不含），起点须早于终点，否则 400 bad_window。成功返回 201 和 tenant、topic、ticket、from、until、active，回单上的时间写 UTC 秒。票号归租户所有。原票重送按绝对时间辨认，200 原回单，同票号改事件或时间退 409 ticket。POST /outbox/reopen 带 tenant、ticket 只撤该张票，200 回单 active=false。撤两次和再送原票都不会重新停收，缺票为 404 no_slip。

没有到期的单仍按原预约。到期的原件、自动重试和人工补发件，只有在本次 tick 的实际时刻可以收件才发。值班员可能错过上一段可以收件的间隙；当前仍在另一段歇班期就继续等。歇班不发 HTTP、不算领取或尝试、不改原定 due。下次自动重试从真正回调的时刻重新算。撤票不代替 tick，不补做过去的投递。其他通知照常送出。

GET /outbox/plan?id=回单号 可选 as_of（同格式时刻）。返回 id、due、next、holds。待投回单从原 due 和 as_of 中较晚的整秒开始（不填取 due），找最早可收件时刻 next。若起算时刻已可收件，不必列未来的歇班。否则列出从起算点一直阻塞到该时刻的全部有效票，包括相交、相接或被另一张包住的票。起算前已经结束的票不列。按 from 由早到晚，同一 from 按票号升序。实际完成或正在投递的回单 next 为 null、holds 为空。找不到回单返回 404 missing。查询不改回单、日报、队列或补发链。

旧接收机向 POST /v1/quiet-shift 送表单 account、kind、slip、minutes，对应租户、事件、票号和持续分钟。直接记歇班起点用 begins；用开班时刻报单则给 opens、after，歇班从开班后经过 after 分钟开始。两种报法选其一，时间必须带时区。分钟填 1–5 位十进制数字，持续分钟取 1 到 10080，偏移取 0 到 10080。报法混用、时间或分钟无效退 400 bad_shift。跨当地午夜按实际经过的分钟推算。旧单与 /outbox/quiet 占用同一个票号，回执仍给 UTC 秒，复班的第一个整秒可以收件。
