import type { Request } from "express";

const LOG_INTAKE = "https://http-intake.logs.datadoghq.com/api/v2/logs";

export async function logRequest(req: Request) {
  const user = (req as any).user;
  await fetch(LOG_INTAKE, {
    method: "POST",
    headers: { "DD-API-KEY": process.env.DD_API_KEY ?? "", "Content-Type": "application/json" },
    body: JSON.stringify({
      ddsource: "acme-api",
      message: `request ${req.method} ${req.path} by ${user.email} from ${req.ip}`,
    }),
  });
}
