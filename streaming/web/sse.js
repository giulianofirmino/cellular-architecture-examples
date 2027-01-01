// [book:st_sse_web]
const notifications = new EventSource("/v1/notifications", { withCredentials: true });
notifications.addEventListener("PurchaseConfirmed", (e) => {
  const purchase = JSON.parse(e.data);
  showSummary(purchase);
});
// [/book:st_sse_web]
