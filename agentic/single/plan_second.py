from __future__ import annotations

from common.channels import consume, publish

from .tasks import agent


# [book:ag_plan_second]
@consume("movie-management.outbound")
async def on_cancel_showtime(event):
    if event["type"] != "ShowtimeCanceled":
        return
    for purchase_id in event["data"]["purchases"]:
        config = {"configurable": {"thread_id": f"cancellation-{purchase_id}"}, "recursion_limit": 12}
        r = await agent.ainvoke({"messages": [{"role": "user", "content":
                f"The showtime of purchase {purchase_id} was canceled. Propose the best exchange to the customer."}]},
                config=config, version="v2")
        if r.interrupts:
            await publish("service.approvals", {"kind": "question", "type": "ExchangeApprovalQuestion",
                                                      "data": {"purchaseId": purchase_id,
                                                               "actions": r.interrupts[0].value["action_requests"]}})
# [/book:ag_plan_second]
