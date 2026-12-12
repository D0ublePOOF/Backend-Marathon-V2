SELECT account, balance FROM bank_upload_row WHERE batch=? AND upload=? ORDER BY row_no;
