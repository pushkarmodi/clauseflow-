import sgMail from "@sendgrid/mail";

sgMail.setApiKey(process.env.SENDGRID_API_KEY ?? "");

export async function sendInvoiceEmail(to: string, name: string, pdfUrl: string) {
  await sgMail.send({
    to,
    from: "billing@acme-support.example",
    subject: `Your invoice, ${name}`,
    html: `<p>Hello ${name}, your invoice is ready: <a href="${pdfUrl}">download</a></p>`,
  });
}
