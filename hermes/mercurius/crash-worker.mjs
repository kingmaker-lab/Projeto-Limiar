import { openDatabase } from './storage.mjs';
import { processDocument } from './mercurius.mjs';

const { options, id } = JSON.parse(process.argv[2]);
const db = await openDatabase(options);
await processDocument(db, id, async () => {
  await new Promise((resolve, reject) => {
    process.send('uncommitted-result-written', error => error ? reject(error) : resolve());
  });
  // Deliberately wait while the parent kills this process, not an exception/rollback in user code.
  await new Promise(() => setInterval(() => {}, 1000));
});
