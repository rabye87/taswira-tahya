// a chat message, from Telegram
import { give } from '../lib/space.js';

export default async function (message, ctx) { await give({ update_id: ctx.update?.update_id, message }); }
