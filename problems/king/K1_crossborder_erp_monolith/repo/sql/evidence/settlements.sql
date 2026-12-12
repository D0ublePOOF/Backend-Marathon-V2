SELECT ref, destination, rate, variance, revision FROM settlements WHERE tenant=? ORDER BY ref;
