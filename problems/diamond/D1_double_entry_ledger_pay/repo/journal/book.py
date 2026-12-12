from database import connect
from atomic import posting_batch
from accounts import open_account, read_balance
from posting import settle
from correction import reverse
from statement import read_statement
from reports import report
from errors import Rejected
from reconciliation import validate_reversal
import closing_service
import bank_service
import ledger_close
import certificates
import review_service
from certificate_transaction import consistent_read

class Book:
    def __init__(self, name):
        self.db = connect(name)

    def close(self):
        self.db.close()

    def dispatch(self, command):
        # Commands arrive from both the current and legacy cashier adapters.
        op = command["op"]
        if op == "health":
            return {"ready": True}
        if op == "balance":
            return read_balance(self.db, command["account"])
        if op == "statement":
            return read_statement(self.db, command["ref"])
        if op == "report":
            return report(self.db, command["name"])
        if op == "closingTurnover":
            from turnover import turnover
            with consistent_read(self.db):
                return turnover(self.db, command)
        if op == "closingRead":
            return closing_service.read(self.db, command["batch"])
        if op in ("closingCertificate", "verifyCertificate"):
            with consistent_read(self.db):
                if op == "closingCertificate":
                    return certificates.make(self.db, command["batch"])
                return certificates.verify(self.db, command)
        if op == "closingLedger":
            return ledger_close.page(self.db, command)
        if op == "closingVoucher":
            return ledger_close.voucher(self.db, command)
        if op in ("bankReviewRead", "bankRead"):
            with consistent_read(self.db):
                if op == "bankReviewRead":
                    return review_service.read(self.db, command)
                return bank_service.read(self.db, command["batch"], command["upload"])
        with posting_batch(self.db):
            if op.startswith("remit"):
                from remittance.desk import dispatch
                return dispatch(self.db, command)
            if op == "bankReview":
                return review_service.review(self.db, command)
            if op == "bankStage":
                return bank_service.stage(self.db, command)
            if op == "bankPublish":
                return bank_service.publish(self.db, command)
            if op == "closingPreview":
                return closing_service.preview(self.db, command["batch"])
            if op == "closingCommit":
                return closing_service.commit(self.db, command["batch"], command["revision"])
            if op == "open":
                return open_account(self.db, command)
            if op == "post":
                return settle(self.db, command)
            if op == "reverse":
                result = reverse(self.db, command)
                validate_reversal(self.db, command["ref"], command["undo"])
                return result
        raise Rejected("INVALID")
