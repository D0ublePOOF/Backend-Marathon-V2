SELECT tenant,pack,sum(covered) FROM usage WHERE pack IS NOT NULL GROUP BY tenant,pack;
