import { readFileSync } from 'node:fs';

// mcpc only accepts the token as an argument. Supply it after exec so journald never captures it in _CMDLINE.
if (process.argv.at(-1) === '--proxy-bearer-token') {
  const token = readFileSync(`${process.env.MCPC_HOME_DIR}/proxy-token`, 'utf8').trim();
  if (!token) throw new Error('Empty Eight Sleep proxy token');
  process.argv.push(token);
}
