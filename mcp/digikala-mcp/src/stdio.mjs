import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { pathToFileURL } from 'node:url';
import { createServer } from './server.mjs';

export async function connectStdio({ stdin, stdout, dependencies } = {}) {
  const server = createServer(dependencies);
  await server.connect(new StdioServerTransport(stdin, stdout));
  return server;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await connectStdio();
