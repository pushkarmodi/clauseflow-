import { createHash } from "crypto";
import * as LaunchDarkly from "launchdarkly-node-server-sdk";

const ld = LaunchDarkly.init(process.env.LD_SDK_KEY ?? "");

// Only an irreversible hash of the account id is sent as the context key.
export async function isEnabled(flag: string, accountId: string): Promise<boolean> {
  const key = createHash("sha256").update(accountId).digest("hex");
  return ld.variation(flag, { kind: "user", key, anonymous: true }, false);
}
