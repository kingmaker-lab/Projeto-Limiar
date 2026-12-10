import { processDocument, receive } from './mercurius.mjs';
import { openDatabase } from './storage.mjs';

const { options, doc } = JSON.parse(process.argv[2]);
const db = await openDatabase(options);
try {
  const start = new Promise(resolve => process.once('message', resolve));
  process.send('ready');
  await start;
  const receipt = await receive(db, doc);
  const result = await processDocument(db, doc.id);
  process.send({ receipt, result });
} finally {
  await db.close();
  process.disconnect();
}
