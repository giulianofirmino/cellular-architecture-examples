from __future__ import annotations

from ..model import STEP_DEADLINE, PurchaseProcess
from .purchase import CancelPurchase, CompletePurchase, ConfirmPurchase
from .ports import Agenda, Commands, Purchases, Processes


class DrivePurchase:
    def __init__(self, processes: Processes, purchases: Purchases, commands: Commands, agenda: Agenda,
                 confirm: ConfirmPurchase, complete: CompletePurchase, cancel: CancelPurchase):
        self.processes, self.purchases, self.commands, self.agenda = processes, purchases, commands, agenda
        self.confirm, self.complete, self.cancel = confirm, complete, cancel

    # [book:drive_purchase]
    async def execute(self, type: str, kind: str, payload: dict, correlation: str,
                       message_id: str | None = None) -> None:
        purchase_id = payload["purchaseId"]
        process = await self.processes.por_id(correlation) or PurchaseProcess(id=correlation, purchase_id=purchase_id)
        decision = process.advance(type, kind, message_id)
        await self.processes.save(process)
        if decision.cancel:
            await self.cancel.execute(purchase_id, reason=type, correlation=correlation)
        if decision.confirm:
            await self.confirm.execute(purchase_id, correlation=correlation)
        if decision.complete:
            await self.complete.execute(purchase_id, correlation=correlation)
        purchase = await self.purchases.por_id(purchase_id)
        for step in decision.steps:
            await self.commands.send(step.context, step.command,
                                       {"purchaseId": purchase_id, "showtimeId": purchase.showtime_id,
                                        "seats": purchase.seats, "amount": purchase.amount.cents},
                                       correlation)
            await self.agenda.schedule(correlation, purchase_id, em=STEP_DEADLINE)
    # [/book:drive_purchase]
