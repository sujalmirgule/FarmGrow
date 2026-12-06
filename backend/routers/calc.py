from fastapi import APIRouter, Depends

from lib.authz import current_member
from lib.calc import sell_vs_store
from models.orm import User
from models.schemas import SellStoreIn, SellStoreOut

router = APIRouter()


@router.post("/calc/sell-vs-store", response_model=SellStoreOut)
async def calc_sell_vs_store(body: SellStoreIn, _: User = Depends(current_member)):
    return sell_vs_store(body)
