export async function lookupCountry(ip: string): Promise<string> {
  const res = await fetch(`https://ipinfo.io/${ip}/country?token=${process.env.IPINFO_TOKEN}`);
  return (await res.text()).trim();
}
