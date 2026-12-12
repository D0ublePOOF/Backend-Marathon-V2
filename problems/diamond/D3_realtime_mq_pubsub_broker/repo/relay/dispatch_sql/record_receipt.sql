INSERT INTO dispatch_receipt(seq,subscriber,token,worker,generation,attempt,disposition,delay,result)
    VALUES(:seq,:subscriber,:token,:worker,:generation,:attempt,:disposition,:delay,:result);
