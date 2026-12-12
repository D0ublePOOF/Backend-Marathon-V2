SELECT t.word,d.id,t.start FROM doc d JOIN term t ON d.id=t.doc WHERE d.retired=0 ORDER BY t.word,d.id,t.start;
