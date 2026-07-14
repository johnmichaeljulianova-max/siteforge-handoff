/**
 * LEAD CAPTURE — Cloudflare Pages Function.
 *
 * This is the ONLY server-side code in the whole system. Everything else is static.
 * A static page cannot send an email; this endpoint is the one live wire, and it is
 * what turns a form fill into money.
 *
 * Deployed automatically by Cloudflare Pages from /functions -> POST /api/lead
 *
 * It does four things:
 *   1. rejects bots (honeypot + optional Turnstile)
 *   2. enforces TCPA consent (a lead without consent is a liability, not an asset)
 *   3. pushes the contact to Brevo AND fires an instant alert to whoever takes the job
 *   4. logs the lead so conversion data flows back into the ROI model
 *
 * Env (set per-project in the Cloudflare dashboard / wrangler secret):
 *   BREVO_API_KEY     required
 *   BREVO_LIST_ID     required — the contact list for this site
 *   OWNER_EMAIL       required — who gets the "new lead" alert
 *   SENDER_EMAIL      required — a verified Brevo sender
 *   SITE_NAME         required — which site this lead came from
 *   TURNSTILE_SECRET  optional — if set, the token is verified
 *   LEADS             optional — a KV namespace binding; if bound, every lead is logged
 */

interface Env {
  BREVO_API_KEY: string;
  BREVO_LIST_ID: string;
  OWNER_EMAIL: string;
  SENDER_EMAIL: string;
  SITE_NAME: string;
  TURNSTILE_SECRET?: string;
  LEADS?: KVNamespace;
}

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json' },
  });

export const onRequestPost: PagesFunction<Env> = async ({ request, env }) => {
  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return json({ ok: false, error: 'bad request' }, 400);
  }

  const get = (k: string) => (form.get(k) ?? '').toString().trim();

  // --- 1. bots -------------------------------------------------------------
  // Honeypot: a hidden field humans never see. If it's filled, it's a bot.
  // Return 200 so the bot thinks it worked and doesn't retry.
  if (get('company')) return json({ ok: true });

  if (env.TURNSTILE_SECRET) {
    const token = get('cf-turnstile-response');
    const v = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
      method: 'POST',
      body: new URLSearchParams({ secret: env.TURNSTILE_SECRET, response: token }),
    }).then((r) => r.json<{ success: boolean }>());
    if (!v.success) return json({ ok: false, error: 'failed verification' }, 403);
  }

  // --- 2. required fields + TCPA consent -----------------------------------
  const name = get('name');
  const phone = get('phone');
  const service = get('service');
  const message = get('message');
  const consent = get('consent');

  if (!name || !phone) {
    return json({ ok: false, error: 'name and phone are required' }, 422);
  }
  // TCPA: without recorded consent this lead is a legal liability, not an asset.
  // We do NOT accept it. Silently storing it would be worse than losing it.
  if (!consent) {
    return json({ ok: false, error: 'consent is required to contact you' }, 422);
  }

  const lead = {
    site: env.SITE_NAME,
    name,
    phone,
    service,
    message,
    consent: true,
    consentText:
      'Agreed to be contacted at the number provided, including by autodialed or ' +
      'prerecorded calls and texts. Consent is not a condition of purchase.',
    ip: request.headers.get('cf-connecting-ip') ?? '',
    userAgent: request.headers.get('user-agent') ?? '',
    referer: request.headers.get('referer') ?? '',
    at: new Date().toISOString(),
  };

  const brevo = (path: string, body: unknown) =>
    fetch(`https://api.brevo.com/v3${path}`, {
      method: 'POST',
      headers: {
        'api-key': env.BREVO_API_KEY,
        'content-type': 'application/json',
        accept: 'application/json',
      },
      body: JSON.stringify(body),
    });

  // --- 3. Brevo: contact + instant owner alert -----------------------------
  // Fire both together. The alert is the one that matters -- a lead that sits in a
  // list for three hours is a lead that already called someone else.
  const results = await Promise.allSettled([
    brevo('/contacts', {
      // Brevo requires an email and REJECTS ".invalid" TLDs, so key the contact off the site's
      // real domain (a synthetic but valid-format address). SMS must be E.164 or Brevo drops
      // the whole contact — normalize to +1XXXXXXXXXX.
      email: `lead-${phone.replace(/\D/g, '')}@${env.SITE_NAME}`,
      attributes: {
        FIRSTNAME: name,
        SMS: '+' + (phone.replace(/\D/g, '').length === 10 ? '1' : '') + phone.replace(/\D/g, ''),
        SERVICE: service,
        MESSAGE: message,
      },
      listIds: [Number(env.BREVO_LIST_ID)],
      updateEnabled: true,
    }),
    brevo('/smtp/email', {
      sender: { email: env.SENDER_EMAIL, name: env.SITE_NAME },
      to: [{ email: env.OWNER_EMAIL }],
      subject: `NEW LEAD — ${service || 'enquiry'} — ${name}`,
      textContent:
        `New lead from ${env.SITE_NAME}\n\n` +
        `Name:    ${name}\n` +
        `Phone:   ${phone}\n` +
        `Service: ${service}\n` +
        `Message: ${message}\n\n` +
        `Page:    ${lead.referer}\n` +
        `Time:    ${lead.at}\n\n` +
        `Consent recorded: yes\n"${lead.consentText}"\n`,
    }),
  ]);

  const failed = results.filter((r) => r.status === 'rejected');

  // --- 4. log the lead ------------------------------------------------------
  // Conversion data is the ONLY trustworthy input we will ever have for the ROI
  // model. Every guess in the scout (CTR, call rate, billable rate) gets replaced
  // by what actually happened here.
  if (env.LEADS) {
    await env.LEADS.put(`${env.SITE_NAME}:${Date.now()}`, JSON.stringify({ ...lead, failed: failed.length }));
  }

  // The lead is captured and logged even if Brevo hiccups. Never lose a lead to a
  // third-party outage -- that is money on the floor.
  return json({ ok: true });
};

export const onRequestGet: PagesFunction = () =>
  json({ ok: false, error: 'POST only' }, 405);
