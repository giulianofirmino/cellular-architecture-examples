from __future__ import annotations

from uuid import uuid4

from common.pending import pending
from common.web import Request, app, in_background, json

requests = pending("requests", "repository of refund requests: write and update")
reimburse = pending("reimburse", "use case that refunds the payment at the gateway")


# [book:rcp_accept]
@app.post("/v1/reimbursements")
async def request_reimbursement(req: Request):
    p = req.json()
    request = {"id": str(uuid4()), "purchaseId": p["purchaseId"], "status": "ACCEPTED"}
    await requests.write(request)
    in_background(reimburse.execute(request))
    return json({"id": request["id"], "status": "ACCEPTED"}, status=202)
# [/book:rcp_accept]
