INSERT INTO dispatch_lifecycle(seq,subscriber,lane,generation,attempt,event_kind,worker,clock,available)
    VALUES(:seq,:subscriber,:lane,:generation,:attempt,:kind,:worker,:clock,:available);
