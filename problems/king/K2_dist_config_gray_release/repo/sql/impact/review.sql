SELECT sample,checkpoint,source,destination,witness,environment,application,stamp
    FROM impact_review WHERE tenant=:tenant AND request=:request;
