export async function recordPageview(path: string) {
  await fetch("https://plausible.io/api/event", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: "pageview", url: `https://app.acme-support.example${path}`, domain: "app.acme-support.example" }),
  });
}
