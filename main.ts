// SPDX-License-Identifier: MIT
// Entrypoint for the three-book cliff runner. The harness speaks
// newline-delimited JSON on stdin and stdout: a hello message
// with capital, fees and caps, then one batch per slot with
// events, marks and the account, then done. Every reply carries
// the mandatory type field and echoes the batch sequence, which
// an earlier family member omitted and failed batch zero for.
// Orders come from strategy.ts; this file only moves bytes,
// and a strategy exception degrades to an empty order list
// for that slot instead of killing the run.
import { createInterface } from 'node:readline';
import { Strategy } from './strategy.ts';

let bot: Strategy | null = null;
const rl = createInterface({ input: process.stdin });
rl.on('line', (line: string) => {
  const text = line.trim();
  if (!text) return;
  let msg: any;
  try { msg = JSON.parse(text); } catch { return; }
  if (msg.type === 'hello') {
    bot = new Strategy(msg);
    process.stdout.write(JSON.stringify({
      type: 'reply', seq: msg.seq ?? 0, orders: [],
    }) + '\n');
    return;
  }
  if (msg.type === 'batch') {
    let orders: any[] = [];
    if (bot) {
      try { orders = bot.onBatch(msg); } catch { orders = []; }
    }
    process.stdout.write(JSON.stringify({
      type: 'reply', seq: msg.seq ?? 0, orders,
    }) + '\n');
    return;
  }
  if (msg.type === 'done') {
    process.stdout.write(JSON.stringify({
      type: 'reply', seq: msg.seq ?? 0, orders: [],
    }) + '\n');
    rl.close();
  }
});
