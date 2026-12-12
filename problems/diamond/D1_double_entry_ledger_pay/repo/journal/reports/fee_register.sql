SELECT l.ref, l.delta AS fee, v.kind FROM legs l JOIN vouchers v USING(ref)
WHERE l.account='@fees' ORDER BY l.ref
