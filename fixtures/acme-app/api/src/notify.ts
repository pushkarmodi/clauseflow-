import Mailjet from "node-mailjet";

const mailjet = Mailjet.apiConnect(process.env.MJ_KEY ?? "", process.env.MJ_SECRET ?? "", {
  config: { host: "api.mailjet.com" },
});

export async function sendAgentDigest(agentEmail: string, openTickets: number) {
  await mailjet.post("send", { version: "v3.1" }).request({
    Messages: [{ To: [{ Email: agentEmail }], Subject: "Daily digest", TextPart: `${openTickets} open tickets` }],
  });
}
