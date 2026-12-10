import * as Sentry from "@sentry/node";
import type { Request, Response, NextFunction } from "express";
import { config } from "./config";

// Central error handling for the Acme Support API.
Sentry.init({
  dsn: "https://3f9a1c2b7d@o412345.ingest.us.sentry.io/5551212",
  environment: config.env,
  tracesSampleRate: 0.1,
});

export function errorHandler(err: Error, req: Request, res: Response, _next: NextFunction) {
  const user = (req as any).user;
  Sentry.setUser({ id: user.id, email: user.email });
  Sentry.captureException(err, { extra: { body: req.body } });
  res.status(500).json({ error: "internal_error" });
}
