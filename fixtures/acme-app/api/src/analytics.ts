import type { Request } from "express";

const ANALYTICS_HOST = "https://api.mixpanel.com";

export async function trackLogin(req: Request) {
  const user = (req as any).user;
  await fetch(`${ANALYTICS_HOST}/track`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify([
      {
        event: "login",
        properties: {
          token: process.env.MIXPANEL_TOKEN,
          distinct_id: user.email,
          $name: user.fullName,
          $ip: req.ip,
        },
      },
    ]),
  });
}
