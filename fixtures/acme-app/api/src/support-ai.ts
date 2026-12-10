import { config } from "./config";

export interface Ticket {
  id: string;
  customerName: string;
  body: string;
}

// Drafts a suggested reply for an agent using an LLM.
export async function draftReply(ticket: Ticket): Promise<string> {
  const res = await fetch("https://api.openai.com/v1/chat/completions", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${process.env.OPENAI_API_KEY}`,
    },
    body: JSON.stringify({
      model: "gpt-4o",
      messages: [
        { role: "system", content: "You draft polite support replies." },
        { role: "user", content: `Customer ${ticket.customerName} wrote:\n${ticket.body}` },
      ],
    }),
  });
  const data = await res.json();
  return data.choices[0].message.content;
}
