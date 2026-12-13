// Advisor training sign-ups for Provence, nonstop.
// Stores name, email, consent and training results in the D1 database bound as DB.
// Everything that is not /api/* is served from the static site.

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });

const clean = (v, max) => (typeof v === 'string' ? v.trim().slice(0, max) : '');
const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const TRACKS = ['generalist', 'luxury', 'cruise', 'update'];

function sameOrigin(request) {
  const origin = request.headers.get('origin');
  return !origin || origin === new URL(request.url).origin;
}

async function body(request) {
  const text = await request.text();
  if (text.length > 4000) return null;
  try { return JSON.parse(text); } catch { return null; }
}

async function signup(request, env) {
  const b = await body(request);
  if (!b) return json({ ok: false, error: 'bad_request' }, 400);
  const name = clean(b.name, 120);
  const email = clean(b.email, 200).toLowerCase();
  const consent = b.consent === true ? 1 : 0;
  const consentText = clean(b.consentText, 400);
  const policyVersion = clean(b.policyVersion, 20);
  if (!name || !EMAIL.test(email) || !policyVersion) return json({ ok: false, error: 'invalid' }, 400);
  const now = new Date().toISOString().slice(0, 19) + 'Z';
  await env.DB.prepare(
    `INSERT INTO advisors (name, email, marketing_consent, consent_text, consent_changed_at, policy_version)
     VALUES (?1, ?2, ?3, ?4, ?5, ?6)
     ON CONFLICT(email) DO UPDATE SET name = excluded.name, marketing_consent = excluded.marketing_consent,
       consent_text = excluded.consent_text, consent_changed_at = excluded.consent_changed_at,
       policy_version = excluded.policy_version, deleted_at = NULL`
  ).bind(name, email, consent, consentText, now, policyVersion).run();
  return json({ ok: true });
}

async function complete(request, env) {
  const b = await body(request);
  if (!b) return json({ ok: false, error: 'bad_request' }, 400);
  const email = clean(b.email, 200).toLowerCase();
  const track = clean(b.track, 20);
  const score = Number.isInteger(b.score) ? b.score : -1;
  const postStatus = b.postStatus === 'posted' ? 'posted' : 'later';
  let postUrl = clean(b.postUrl, 500);
  if (postUrl && !/^https?:\/\//i.test(postUrl)) postUrl = '';
  if (!EMAIL.test(email) || !TRACKS.includes(track) || score < (track === 'update' ? 4 : 6) || score > (track === 'update' ? 5 : 8)) return json({ ok: false, error: 'invalid' }, 400);
  const advisor = await env.DB.prepare('SELECT id FROM advisors WHERE email = ?1 AND deleted_at IS NULL').bind(email).first();
  if (!advisor) return json({ ok: false, error: 'not_signed_up' }, 404);
  await env.DB.prepare(
    `INSERT INTO completions (advisor_id, track, score, post_status, post_url) VALUES (?1, ?2, ?3, ?4, ?5)
     ON CONFLICT(advisor_id, track) DO UPDATE SET score = MAX(score, excluded.score),
       post_status = CASE WHEN excluded.post_status = 'posted' THEN 'posted' ELSE post_status END,
       post_url = COALESCE(NULLIF(excluded.post_url, ''), post_url)`
  ).bind(advisor.id, track, score, postStatus, postUrl || null).run();
  return json({ ok: true });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname.startsWith('/api/')) {
      if (request.method !== 'POST') return json({ ok: false, error: 'method' }, 405);
      if (!sameOrigin(request)) return json({ ok: false, error: 'origin' }, 403);
      try {
        if (url.pathname === '/api/advisors/signup') return await signup(request, env);
        if (url.pathname === '/api/advisors/complete') return await complete(request, env);
      } catch (e) {
        return json({ ok: false, error: 'server' }, 500);
      }
      return json({ ok: false, error: 'not_found' }, 404);
    }
    return env.ASSETS.fetch(request);
  },
};
