import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const python=fileURLToPath(new URL(process.platform==='win32'?'../../.venv/Scripts/python.exe':'../../.venv/bin/python',import.meta.url));
const child=spawnSync(python,['e2e/server.py'],{stdio:'inherit'});
if(child.error)console.error(child.error.message);
process.exitCode=child.status??1;
