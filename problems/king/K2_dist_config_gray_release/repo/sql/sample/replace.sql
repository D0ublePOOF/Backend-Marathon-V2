INSERT INTO sample_index(tenant,ticket,stamp,entries,rebuilds) VALUES(:tenant,:ticket,:stamp,:entries,:rebuilds)
ON CONFLICT(tenant,ticket) DO UPDATE SET stamp=excluded.stamp,entries=excluded.entries,rebuilds=excluded.rebuilds;
