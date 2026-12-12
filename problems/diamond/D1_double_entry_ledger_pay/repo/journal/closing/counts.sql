SELECT count(*) FILTER (WHERE kind='P') AS posted, count(*) FILTER (WHERE kind='R') AS reversed FROM vouchers;
