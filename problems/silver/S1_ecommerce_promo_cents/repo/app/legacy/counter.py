from fastapi import APIRouter, HTTPException, Request
from app.legacy.receipt import receipt, translate
from app.services.checkout import create_order

router = APIRouter()


@router.post("/counter/v1/sales", status_code=201)
def sale(packet: dict, request: Request):
    with request.app.state.SessionLocal() as db:
        try:
            return receipt(create_order(db, translate(packet), packet.get("vouchers", [])))
        except (KeyError, ValueError) as e:
            raise HTTPException(400, detail=str(e)) from e
