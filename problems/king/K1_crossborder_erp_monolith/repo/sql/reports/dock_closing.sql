SELECT ref,destination,variance,revision
FROM settlements WHERE tenant=? ORDER BY revision
