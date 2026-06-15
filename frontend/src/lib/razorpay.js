import { api, API_BASE } from "@/lib/api";

/**
 * Open the Razorpay Checkout modal for a backend-created order.
 * @param {object} opts
 *  - kind: 'plan' | 'domain'
 *  - body: payload for the order endpoint
 *  - onSuccess: invoked with {kind} after server-side verify
 *  - onFailure: invoked with error message
 */
export async function openRazorpayCheckout({ kind, body, onSuccess, onFailure }) {
  if (typeof window === "undefined" || !window.Razorpay) {
    onFailure?.("Razorpay script not loaded");
    return;
  }
  const path = kind === "plan" ? "/payments/order/plan" : "/payments/order/domain";
  let order;
  try {
    order = (await api.post(path, body)).data;
  } catch (e) {
    onFailure?.(e.response?.data?.detail || e.message);
    return;
  }
  const options = {
    key: order.key_id,
    amount: order.amount,
    currency: order.currency,
    order_id: order.order_id,
    name: "DeployDock",
    description: kind === "plan" ? `${order.plan_name} (${order.interval}ly)` : `Domain: ${order.domain}`,
    image: "https://avatars.githubusercontent.com/in/1201222?s=120",
    theme: { color: "#FB923C" },
    prefill: order.user || {},
    notes: { kind },
    handler: async (res) => {
      try {
        await api.post("/payments/verify", {
          razorpay_order_id: res.razorpay_order_id,
          razorpay_payment_id: res.razorpay_payment_id,
          razorpay_signature: res.razorpay_signature,
        });
        onSuccess?.({ kind });
      } catch (e) {
        onFailure?.(e.response?.data?.detail || "Verification failed");
      }
    },
    modal: {
      ondismiss: () => onFailure?.("Payment cancelled"),
    },
  };
  const rzp = new window.Razorpay(options);
  rzp.on("payment.failed", (resp) => onFailure?.(resp.error?.description || "Payment failed"));
  rzp.open();
}

export function invoicePdfUrl(invoiceId) {
  return `${API_BASE}/invoices/${invoiceId}/pdf`;
}
