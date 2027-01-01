# context: Router, Translator
# [book]
TOPOLOGY = [
    Translator("purchase-confirmed-for-issuance", origin="ticket-purchase.outbound",
               type="PurchaseConfirmed", generates="IssueTickets", destination="commands.routing"),
    Router("command-router", origin="commands.routing",
           routes={"IssueTickets": "ticket-issuance.inbound"}),
]
# [/book]
