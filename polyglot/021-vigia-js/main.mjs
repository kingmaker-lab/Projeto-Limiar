import {createReadStream} from 'node:fs';
import {Summary} from './summary.mjs';

const args = process.argv.slice(2);
const usage = 'Uso: node main.mjs [--json] [arquivo.ndjson|-]';

if (args.length === 1 && args[0] === '--help') {
  console.log(usage);
} else if (args.length === 1 && args[0] === '--version') {
  console.log('vigia 1.1.0');
} else {
  if (args[0] === '--json') args.shift();
  if (args.length > 1 || args[0]?.startsWith('--')) {
    console.error(usage);
    process.exit(1);
  }
  const summary = new Summary();
  const input = args[0] && args[0] !== '-' ? createReadStream(args[0]) : process.stdin;
  let lineNumber = 1;
  try {
    let line = '';
    input.setEncoding('utf8');
    const add = () => {
      if (line.trim()) summary.add(JSON.parse(line));
      line = '';
      lineNumber++;
    };
    for await (const chunk of input) {
      let start = 0;
      for (let end = chunk.indexOf('\n'); end !== -1; end = chunk.indexOf('\n', start)) {
        if (line.length + end - start > 4096) throw Error('line exceeds 4096 characters');
        line += chunk.slice(start, end);
        add();
        start = end + 1;
      }
      if (line.length + chunk.length - start > 4096) throw Error('line exceeds 4096 characters');
      line += chunk.slice(start);
    }
    if (line) add();
    console.log(JSON.stringify(summary.report(), null, 2));
  } catch (error) {
    console.error(error.code ? error.message : `line ${lineNumber || 1}: ${error.message}`);
    process.exitCode = error.code ? 3 : 1;
  }
}
