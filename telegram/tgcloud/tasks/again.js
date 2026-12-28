// a message that came while the Space slept: once more
import { give } from '../lib/space.js';

export default async function ({ update, n }) { await give(update, n); }
