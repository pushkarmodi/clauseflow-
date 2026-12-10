// Summaries run on the EU-hosted Mistral API, which is a listed subprocessor.
export async function summarizeThread(thread: string): Promise<string> {
  const res = await fetch("https://api.mistral.ai/v1/chat/completions", {
    method: "POST",
    headers: { Authorization: `Bearer ${process.env.MISTRAL_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({ model: "mistral-small-latest", messages: [{ role: "user", content: `Summarize:\n${thread}` }] }),
  });
  return (await res.json()).choices[0].message.content;
}
