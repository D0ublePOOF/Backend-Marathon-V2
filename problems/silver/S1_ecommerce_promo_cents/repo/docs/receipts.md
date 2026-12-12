# 门店对账

旧收银台把每行称为 stock、units，使用 /counter/v1/sales 提交 lines 和 vouchers。回单列出按行实付和订单净额。财务在 /counter/v1/daybook 按订单号码逐笔核对 paid、credited 和 outstanding。
