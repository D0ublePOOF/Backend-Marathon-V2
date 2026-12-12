SELECT ref, payer, amount, fee FROM live_transfers WHERE amount>=1000000 ORDER BY amount DESC, ref
