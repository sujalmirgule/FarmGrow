"""Deterministic calculators shared by the UI and the AI assistant (the AI never does the arithmetic itself)."""

from models.schemas import SellStoreIn, SellStoreOut

LABELS = [
    "All prices and costs are user-entered inputs.",
    "The future price is the user's own assumption, not a FarmGrow or AI prediction.",
    "Results are estimates, not guaranteed returns.",
]


def sell_vs_store(i: SellStoreIn) -> SellStoreOut:
    rate = i.storage_rate_per_qtl_month
    if rate is None:
        rate = (i.storage_rate_per_tonne_month or 0) / 10  # 1 tonne = 10 quintals
    qty = i.qty_qtl
    sell_gross = qty * i.price_now_per_qtl
    sell_net = sell_gross - i.transport_cost
    kept = qty * (1 - i.wastage_pct / 100)
    store_gross = kept * i.assumed_future_price_per_qtl
    storage_cost = qty * rate * i.storage_months
    store_net = store_gross - storage_cost - i.transport_cost - i.handling_cost
    breakeven = (sell_net + storage_cost + i.transport_cost + i.handling_cost) / kept if kept > 0 else None
    diff = store_net - sell_net
    r = lambda x: round(x, 2)  # noqa: E731
    return SellStoreOut(
        inputs=i, sell_now_gross=r(sell_gross), sell_now_net=r(sell_net), stored_qty_after_wastage_qtl=r(kept),
        wastage_qty_qtl=r(qty - kept), store_gross=r(store_gross), storage_cost=r(storage_cost), store_net=r(store_net),
        difference=r(diff), breakeven_future_price_per_qtl=r(breakeven) if breakeven is not None else None,
        verdict="store_estimated_better" if diff > 0 else "sell_now_estimated_better" if diff < 0 else "equal",
        labels=LABELS,
    )
