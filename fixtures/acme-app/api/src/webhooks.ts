export interface TicketEvent {
  ticketId: string;
  requesterEmail: string;
  requesterName: string;
  subject: string;
}

// Forwards new tickets to the customer success automation.
export async function notifyAutomation(ev: TicketEvent) {
  await fetch("https://hooks.zapier.com/hooks/catch/918273/acme/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(ev),
  });
}
