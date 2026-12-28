// every minute (tgcloud.jsonc): finished videos and progress
import { ask, run, theKey } from '../lib/space.js';

export default async function () { const key = await theKey(); if (!key) return; const r = await ask(key, '/hook/outbox'); if (r.out) await run(key, r.out); }
