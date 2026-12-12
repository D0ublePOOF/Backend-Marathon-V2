import json
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from app.models import ReturnSlip
from app.services.return_slips import SlipError, issue

router = APIRouter()


@router.post("/api/orders/{order_id}/refund-slip")
def refund_slip(order_id: int, packet: dict, request: Request):
    with request.app.state.SessionLocal() as db:
        try:
            status, receipt = issue(db, order_id, packet)
        except SlipError as error:
            raise HTTPException(error.status, detail=str(error)) from error
        return JSONResponse(receipt, status_code=status)


@router.get("/counter/v1/refund-slip/{order_id}/{ticket}")
def reprint(order_id: int, ticket: str, request: Request):
    with request.app.state.SessionLocal() as db:
        record = db.get(ReturnSlip, (order_id, ticket.strip()))
        if record is None:
            raise HTTPException(404, detail="no_slip")
        receipt = json.loads(record.contents)
        return {"sale": order_id, "slip": receipt["ticket"], "credit": receipt["refund_cents"],
                "to_date": receipt["total_refunded_cents"],
                "rows": [{"stock": row["sku"], "units": row["quantity"], "net": row["cents"]}
                         for row in receipt["lines"]]}
