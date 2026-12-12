SELECT a.doc,a.rev AS withdrawn,b.rev AS restored FROM revision a JOIN revision b ON b.doc=a.doc AND b.rev=a.rev+1 WHERE a.retired=1 AND b.retired=0 ORDER BY a.doc,a.rev;
