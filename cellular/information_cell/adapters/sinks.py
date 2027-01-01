from common.channels import consume


def channel(bronze):
    # [book:266]
    consume("ticket-purchase.outbound", lambda e: bronze.write("purchases", e))
    # [/book:266]


def signals(bronze, signals):
    # [book:267]
    for type in ("PurchaseConfirmed", "PurchaseCanceled"):
        signals.on(type, lambda s: bronze.write("purchases", s))
    # [/book:267]
